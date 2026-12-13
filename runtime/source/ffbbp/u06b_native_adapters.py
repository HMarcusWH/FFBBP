"""Optional native GPyTorch / PyG prototypes for isolated worker environments.

These are real library entrypoints when installed, never silent torch-only
substitutes. Native execution is assessed for an explicitly recorded environment;
it does not qualify a trained model, independent worker or scientific claim.
"""
from __future__ import annotations
import importlib.util,math
from .common import Refusal
from .u06_exact_gp_contract import exact_torch_gp,_rows
from .u06b_u05_bridge import normalized_proposal_from_logits
from .u05_joint import JointPopulationModel


def environment_report():
    try:
        import torch
        version = str(torch.__version__)
    except (ImportError, OSError):
        version = None
    keys={'GPYTORCH':'gpytorch','LINEAR_OPERATOR':'linear_operator','PYG':'torch_geometric'}
    return {'schema':'U06B_NATIVE_HOST_ADMISSION_PREFLIGHT_V1',
            'python':__import__('sys').version.split()[0], 'torch':version,
            'modules_available':{k:version is not None and importlib.util.find_spec(v) is not None for k,v in keys.items()},
            'native_source_pin_accepted':False,'real_native_parity_executed_by_preflight':False}


def native_gpytorch_exact_regression(*,train_points,train_values,query_points,noise_variances,
                                      time_lengthscale_seconds,spatial_lengthscale_meters,
                                      kernel_variance,prior_mean=0.0,data_role='SYNTHETIC_TRAINING'):
    """Fixed-hyperparameter exact GP through GPyTorch, if actually installed.

    No hyperparameter fitting, independent calibration, source-authentication,
    interval rounding guarantee or U05 model-law mutation is implied.
    """
    # Keep training partition and input checks ahead of optional imports.
    try:
        baseline = exact_torch_gp(
            train_points=train_points, train_values=train_values, query_points=query_points,
            noise_variances=noise_variances, time_lengthscale_seconds=time_lengthscale_seconds,
            spatial_lengthscale_meters=spatial_lengthscale_meters,
            kernel_variance=kernel_variance, prior_mean=prior_mean, data_role=data_role)
    except Refusal as exc:
        if not isinstance(exc.__cause__, (ImportError, OSError)):
            raise
        raise Refusal('U06B GPyTorch reference environment missing') from exc
    except (ImportError, OSError) as exc:
        raise Refusal('U06B GPyTorch reference environment missing') from exc
    if (importlib.util.find_spec('gpytorch') is None or
            importlib.util.find_spec('linear_operator') is None):
        raise Refusal('U06B GPyTorch/linear_operator native environment missing')
    try:
        import torch, gpytorch
    except (ImportError, OSError) as exc:
        raise Refusal('U06B GPyTorch/linear_operator native environment missing') from exc
    x=torch.tensor(_rows(train_points,'training'),dtype=torch.float64,device='cpu')
    q=torch.tensor(_rows(query_points,'queries'),dtype=torch.float64,device='cpu')
    y=torch.tensor(train_values,dtype=torch.float64,device='cpu')
    nv=torch.tensor(noise_variances,dtype=torch.float64,device='cpu')
    # These are supplied measurement variances, not trainable regularizers.
    # GPyTorch otherwise raises small double variances to 1e-6 silently apart
    # from a warning, which changes the conditioned model.
    with gpytorch.settings.min_fixed_noise(double_value=0.):
        lik=gpytorch.likelihoods.FixedNoiseGaussianLikelihood(noise=nv,learn_additional_noise=False)
    class Model(gpytorch.models.ExactGP):
        def __init__(self,xx,yy,likelihood):
            super().__init__(xx,yy,likelihood)
            self.mean_module=gpytorch.means.ConstantMean()
            self.covar_module=gpytorch.kernels.ScaleKernel(
                gpytorch.kernels.RBFKernel(ard_num_dims=3))
        def forward(self,xx):
            return gpytorch.distributions.MultivariateNormal(self.mean_module(xx),self.covar_module(xx))
    with torch.device('cpu'):
        model=Model(x,y,lik).to(dtype=torch.float64,device='cpu')
    # Passing Python floats lets library setters construct default-dtype
    # tensors first. Preserve the represented binary64 hyperparameters.
    model.mean_module.initialize(constant=torch.tensor(prior_mean,dtype=torch.float64,device='cpu'))
    model.covar_module.initialize(outputscale=torch.tensor(kernel_variance,dtype=torch.float64,device='cpu'))
    model.covar_module.base_kernel.initialize(lengthscale=torch.tensor([
        float(time_lengthscale_seconds),float(spatial_lengthscale_meters),
        float(spatial_lengthscale_meters)],dtype=torch.float64,device='cpu'))
    model.eval();lik.eval()
    try:
        with torch.no_grad(),gpytorch.settings.fast_pred_var(False):
            dist=model(q)
            native_mean=dist.mean
            native_cov=dist.covariance_matrix
            size=len(q)
            if (tuple(native_mean.shape)!=(size,) or tuple(native_cov.shape)!=(size,size)
                    or not bool(torch.all(torch.isfinite(native_mean)))
                    or not bool(torch.all(torch.isfinite(native_cov)))):
                raise Refusal('U06B invalid native GP moment shape or value')
            eigenvalues=torch.linalg.eigvalsh((native_cov+native_cov.T)/2)
            if (not torch.allclose(native_cov,native_cov.T,rtol=0.,atol=1e-12)
                    or not bool(torch.all(torch.isfinite(eigenvalues)))
                    or float(eigenvalues.min()) < -1e-9):
                raise Refusal('U06B invalid native GP covariance')
            mean=native_mean.tolist()
            cov=native_cov.tolist()
    except Refusal:
        raise
    except Exception as exc:
        raise Refusal('U06B GPyTorch native evaluation failed') from exc
    refm=baseline['posterior_mean'];refc=baseline['posterior_covariance']
    if any(abs(a-b)>1e-7 for a,b in zip(mean,refm)) or any(
        abs(cov[i][j]-refc[i][j])>1e-7 for i in range(len(cov)) for j in range(len(cov))):
        raise Refusal('U06B native GP parity violation')
    return {'schema':'U06B_NATIVE_GPYTORCH_REFERENCE_V1', 'gpytorch_version':gpytorch.__version__,
            'time_seconds_space_meters':True,'train_n':len(x),'query_n':len(q),
            'latent_mean':mean,'latent_covariance':cov,
            'max_reference_mean_abs_error':max(abs(a-b) for a,b in zip(mean,refm)),
            'max_reference_cov_abs_error':max(abs(cov[i][j]-refc[i][j]) for i in range(len(cov)) for j in range(len(cov))),
            'full_U05_joint_likelihood_unchanged':True,'independent_model_science_qualified':False,
            'native_model_source_authenticated_externally':False,
            'numerical_enclosure_certified':False}


def _graph_spec(model,world):
    """Deterministic U05 world -> graph features (not source observations)."""
    if not isinstance(model,JointPopulationModel):raise Refusal('U06B U05 model required')
    model.group.validate_world(world)
    field,_,entities,part=world
    b=model.base
    # Global context node followed by actual live entities, not fixed phantom slots.
    f0,f1=b.field_values[field]
    nodes=[[1.,float(f0),float(f1),0.,0.,0.]]
    index={}
    for idx,(entity_id,site,w) in enumerate(entities,1):
        wa=b.influence_options[w] if not model.continuous else w
        nodes.append([0.,float(f0),float(f1),float(site)/max(1,b.site_count-1),float(wa[0]),float(wa[1])])
        index[entity_id]=idx
    edges=[]
    for idx in range(1,len(nodes)):edges.extend([(0,idx),(idx,0)])
    for block in part:
        for i in block:
            for j in block:
                if i!=j:edges.append((index[i],index[j]))
    if not edges:edges=[(0,0)]
    return nodes,edges


def native_pyg_logits(model,worlds,*,seed=17,allow_untrained_research=False):
    """Real PyG graph encoder producing proposal-only logits when available.

    An untrained deterministic network is for research parity only. It is
    never admitted as a trained, calibrated, or independent native worker.
    """
    if allow_untrained_research is not True:raise Refusal('U06B untrained graph proposals are research only')
    if type(seed) is not int or seed<0 or seed>2**32-1:raise Refusal('U06B graph seed')
    if not isinstance(worlds,(tuple,list)) or not 1<=len(worlds)<=2000:
        raise Refusal('U06B graph support')
    specs=[_graph_spec(model,w) for w in worlds]
    if importlib.util.find_spec('torch_geometric') is None:
        raise Refusal('U06B native PyG environment missing')
    try:
        import torch
        from torch_geometric.data import Data, Batch
        from torch_geometric.nn import GCNConv, global_mean_pool
    except (ImportError, OSError) as exc:
        raise Refusal('U06B native PyG environment missing') from exc
    data=[]
    for nodes,edges in specs:
        data.append(Data(x=torch.tensor(nodes,dtype=torch.float32,device='cpu'),
                         edge_index=torch.tensor(edges,dtype=torch.long,device='cpu').T.contiguous()))
    batch=Batch.from_data_list(data)
    # Isolated research workers must not reseed their caller or any GPU device.
    # fork_rng restores the CPU stream on both success and exceptional exit.
    with torch.random.fork_rng(devices=[]),torch.device('cpu'),torch.no_grad():
        torch.random.default_generator.manual_seed(seed)
        layer1=GCNConv(6,12).to(dtype=torch.float32,device='cpu')
        layer2=GCNConv(12,1).to(dtype=torch.float32,device='cpu')
        try:
            h=torch.relu(layer1(batch.x,batch.edge_index))
            output=layer2(h,batch.edge_index)
            logit=global_mean_pool(output,batch.batch).flatten().tolist()
        except RuntimeError as exc:
            raise Refusal('U06B native graph evaluation failed') from exc
    if len(logit)!=len(worlds) or not all(math.isfinite(float(z)) for z in logit):
        raise Refusal('U06B invalid native graph logits')
    return {'schema':'U06B_NATIVE_PYG_UNTRAINED_GRAPH_SCORES_V1',
            'pyg_version':__import__('torch_geometric').__version__,
            'graph_logits':[float(z) for z in logit],
            'proposal_q':normalized_proposal_from_logits(logit),
            'model_digest':model.model_digest,
            'trained_checkpoint_admitted':False,'scientific_qualification':False,
            'native_worker_host_qualified':False,'proposal_only':True}
