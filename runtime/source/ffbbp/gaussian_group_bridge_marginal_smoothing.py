"""E3/G full-joint finite-cloud forward-filter/backward *marginal* smoothing.

This is FFBSm ON THE FROZEN EMPIRICAL FILTERING CLOUDS, not exact smoothing
of the continuous generative model. Every represented child transition is
weighted by the actual normalized G-family state-and-event density. It removes
FFBSi's conditional backward-path Monte Carlo variance but cannot recover
unrepresented forward hypotheses. Quadratic work is explicitly bounded.
"""
from __future__ import annotations
import math
from .common import BudgetExceeded, NumericInconclusive, Refusal, digest
from .gaussian_group_bridge_history_smoothing import GaussianGroupBridgeHistorySmoother
from .variable_group import _grouped


def _normalized_positive(row, label):
    if any(not math.isfinite(x) or x < 0 for x in row):
        raise NumericInconclusive('invalid ' + label + ' mass')
    z = math.fsum(row)
    if not 0 < z < math.inf or abs(z - 1.) > 1e-8:
        raise NumericInconclusive('unnormalized ' + label + ' mass')
    return [x/z for x in row]


def _ess(row):
    z = math.fsum(p*p for p in row)
    return 1./z if z>0 else 0.


def _summarize(model, cloud, weights, epoch):
    weights = _normalized_positive(weights, 'smoothed cloud')
    max_live = model.group.base.max_live
    max_ids = model.group.base.max_ever_born
    nfields = len(model.group.base.field_values)
    nsites = model.group.base.site_count
    nextensions = model.observation.E
    cardinality={str(k):math.fsum(p for point,p in zip(cloud,weights) if len(point.state[0][2])==k)
                 for k in range(max_live+1)}
    field={str(k):math.fsum(p for point,p in zip(cloud,weights) if point.state[0][0]==k)
           for k in range(nfields)}
    events={kind:math.fsum(p for point,p in zip(cloud,weights) if point.event==kind)
            for kind in ('STAY','SPLIT','MERGE')}
    expected = math.fsum(float(k)*v for k,v in ((int(k),v) for k,v in cardinality.items()))
    ordinals={}
    pairs=[]
    for i in range(max_ids):
        entries=[]
        for point,p in zip(cloud,weights):
            individual=next((x for x in point.state[0][2] if x[0]==i),None)
            if individual is not None:
                entries.append((p,individual,dict(point.state[1])[i]))
        mass=math.fsum(x[0] for x in entries)
        if mass>0:
            means=[math.fsum(w*row[2][k] for w,row,e in entries)/mass for k in (0,1)]
            ordinals[str(i)]={
                'p_present':mass,
                'w_mean_given_present':means,
                'w_variance_given_present':[max(0., math.fsum(w*row[2][k]**2 for w,row,e in entries)/mass-means[k]**2) for k in (0,1)],
                'extent_given_present':{str(e):math.fsum(w for w,row,extent in entries if extent==e)/mass for e in range(nextensions)},
                'site_given_present':{str(s):math.fsum(w for w,row,extent in entries if row[1]==s)/mass for s in range(nsites)}}
    for i in range(max_ids):
        for j in range(i+1,max_ids):
            both=0.;together=0.
            for point,w in zip(cloud,weights):
                living={x[0] for x in point.state[0][2]}
                if i in living and j in living:
                    both+=w
                    if _grouped(point.state[0][3],i,j):together+=w
            if both>0:
                pairs.append({'birth_ordinals':[i,j],'p_both_exist':both,
                              'p_both_exist_and_cogroup':together,
                              'p_cogroup_given_both':together/both})
    return {'epoch':epoch,'cardinality_posterior':cardinality,'field_posterior':field,
            'event_posterior':events,'expected_cardinality':expected,
            'ordinal_posteriors':ordinals,'ordinal_pair_posteriors':pairs}


class GaussianGroupBridgeMarginalSmoother(GaussianGroupBridgeHistorySmoother):
    def smooth_marginal(self, *, max_backward_terms=12000,
                        max_spatial_assignments=20000, return_weights=False):
        """Deterministic conditional FFBSm on represented weighted clouds.

        Recursion: gamma_T(j)=w_T(j),
        gamma_t(i)=w_t(i) sum_j gamma_{t+1}(j) K_{ij}/sum_k w_t(k)K_{kj}.
        K includes the actual next transition event, extent, continuous Beta
        weight density, field evolution, group and interacting site dynamics.

        Zero-support *positive-mass* children refuse; no partial posterior.
        Neither this nor a high ESS certifies distance to the full posterior.
        """
        if type(return_weights) is not bool:
            raise Refusal('marginal weight export flag must be boolean')
        if not self.epochs or len(self.clouds)!=len(self.epochs):
            raise Refusal('marginal smoother requires complete frozen forward clouds')
        if type(max_backward_terms) is not int or not 1<=max_backward_terms<=3_000_000:
            raise Refusal('marginal backward term budget')
        if type(max_spatial_assignments) is not int or not 1<=max_spatial_assignments<=200_000:
            raise Refusal('marginal spatial normalization budget')
        T=len(self.clouds); N=len(self.clouds[0])
        if any(len(cloud)!=N for cloud in self.clouds) or N!=self.count:
            raise NumericInconclusive('inconsistent retained forward cloud count')
        planned=(T-1)*N*N
        if planned>max_backward_terms:
            raise BudgetExceeded('FFBSm all-pairs bound exceeded; no partial smoothing')
        forward=[_normalized_positive([p.weight for p in cloud], 'forward cloud') for cloud in self.clouds]
        smoothed=[None]*T
        smoothed[-1]=forward[-1][:]
        calls=0;rejected_children=0;conditional_ess_min=math.inf;conditional_ess_mean=[]
        # A tiny cache is deliberately bounded by the number of evaluated pairs.
        # Duplicate forward states can occur after resampling; no model-law change.
        memo={}
        for t in range(T-2,-1,-1):
            previous=self.clouds[t];later=self.clouds[t+1]
            nxt=[0.]*N;ess_weighted=0.;positive_child_mass=0.
            for j,child in enumerate(later):
                child_mass=smoothed[t+1][j]
                if child_mass<=0:continue
                logterms=[]
                for i,parent in enumerate(previous):
                    if forward[t][i]<=0:
                        logterms.append(-math.inf);continue
                    key=(parent.state,child.state,child.event)
                    if key not in memo:
                        if len(memo)>=max_backward_terms:
                            raise BudgetExceeded('FFBSm transition cache work budget exceeded')
                        density=self.model.transition_density(parent.state,child.state,child.event,
                                               max_spatial_assignments=max_spatial_assignments)
                        calls+=1
                        if not math.isfinite(density) or density<0:
                            raise NumericInconclusive('invalid G-family backward density')
                        memo[key]=density
                    d=memo[key]
                    logterms.append(math.log(forward[t][i])+math.log(d) if d>0 else -math.inf)
                peak=max(logterms)
                if peak==-math.inf:
                    rejected_children+=1
                    raise NumericInconclusive('positive child posterior has zero represented predecessor transition support')
                shifted=[math.exp(v-peak) if v>-math.inf else 0. for v in logterms]
                den=math.fsum(shifted)
                if den<=0 or not math.isfinite(den):
                    raise NumericInconclusive('invalid FFBSm conditional denominator')
                row=[v/den for v in shifted]
                row_ess=_ess(row)
                conditional_ess_min=min(conditional_ess_min,row_ess)
                ess_weighted+=child_mass*row_ess
                positive_child_mass+=child_mass
                for i,v in enumerate(row):
                    if v>0:nxt[i]+=child_mass*v
            z=math.fsum(nxt)
            if not 0<z<math.inf or abs(z-1)>1e-8:
                raise NumericInconclusive('FFBSm mass conservation failed')
            smoothed[t]=[p/z for p in nxt]
            conditional_ess_mean.append(ess_weighted/positive_child_mass)
        summaries=[_summarize(self.model,cloud,row,t) for t,(cloud,row) in enumerate(zip(self.clouds,smoothed))]
        diagn=[]
        for t,(a,b) in enumerate(zip(forward,smoothed)):
            tv=math.fsum(abs(x-y) for x,y in zip(a,b))*.5
            nz=sum(p>0 for p in b)
            diagn.append({'epoch':t,'forward_cloud_ess':_ess(a),
                          'smoothed_cloud_ess':_ess(b),
                          'smoothed_positive_particle_indices':nz,
                          'filter_to_smoother_cloud_TV':tv,
                          'max_smoothed_particle_mass':max(b)})
        result={'status':'E3_G_GAUSSIAN_FFBSM_CLOUD_MARGINALS','claim':'SOFT_ONLY',
                'method':'DETERMINISTIC_EXACT_TRANSITION_FINITE_CLOUD_FFBSM',
                'model_digest':self.model.model_digest,
                'source_digest':digest([ep.to_dict() for ep in self.epochs]),
                'physical_epochs':T,'particle_count':N,
                'log_evidence_estimate':self.log_evidence,
                'smoothed_epochs':summaries,
                'diagnostics':{'planned_pair_slots':planned,'distinct_transition_density_evaluations':calls,
                               'cached_unique_densities':len(memo),
                               'min_backward_conditional_ess':conditional_ess_min if T>1 else None,
                               'mean_conditional_ess_by_backward_step':list(reversed(conditional_ess_mean)),
                               'zero_supported_positive_children':rejected_children,
                               'per_epoch':diagn,'forward_model_ess':[row['ess'] for row in self.trace],
                               'max_backward_terms':max_backward_terms},
                'assurance':{'exact_conditional_backward_over_retained_clouds':True,
                             'joint_G_population_group_event_extent_field_W_density':True,
                             'Monte_Carlo_backward_path_draw_noise':False,
                             'true_continuous_model_posterior_exact':False,
                             'unrepresented_forward_cloud_states_recovered':False,
                             'global_posterior_error_certificate':False,
                             'real_domain_validation':False}}
        if return_weights:
            result['smoothed_cloud_weights']=[[float(v) for v in row] for row in smoothed]
            result['forward_cloud_weights']=[[float(v) for v in row] for row in forward]
        return result


def conditional_ffbsi_hoeffding_radius(path_count,query_count,delta=0.05):
    """Simultaneous confidence radius for bounded [0,1] FFBSi sample queries.

    Valid only conditional on a frozen cloud and *independent* seeded backward
    draws using the exact conditional cloud transition law. Not a full
    posterior/particle approximation confidence bound or a ratio bound.
    """
    if type(path_count) is not int or not 1<=path_count<=3000:
        raise Refusal('conditional FFBSi path count')
    if type(query_count) is not int or not 1<=query_count<=1000000:
        raise Refusal('conditional query count')
    if not 0<delta<1 or not math.isfinite(delta):
        raise Refusal('invalid conditional MC delta')
    return math.sqrt(math.log(2*query_count/delta)/(2*path_count))
