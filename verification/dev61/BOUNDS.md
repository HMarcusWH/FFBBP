# Finite histories with uncertain acquisition times

[The smoother](runtime/ffbbp/dev61_bounds.py) computes likelihoods from emission probabilities, integrates a joint clock law, and bounds the mass lost by selecting associations and trajectories. The unit of comparison is a complete tuple of clock hypothesis, physical states and mark origins. A projection onto a labelled entity, group or field inherits the joint total variation bound if the supplied state represents that quantity.

Use `from ffbbp.dev61_bounds import association_smoothing` and call `association_smoothing(request, association_width=16, beam_width=64)`. The [executable example](tests/test_bounds.py) defines `case()`, together with a separate generative enumerator. Inputs use integers and rational strings. Output fractions are strings.

## Input law

The request has four fields.

| Field | Meaning |
| --- | --- |
| `schema` | `FFBBP_DEV61_ASSOCIATION_HISTORY_V1` |
| `history` | [DEV60 finite or interval history](../DEV60_JOINT.md). Prior bounds must admit a probability distribution. Use `missing` in every observation slot. All scan information enters through the next two fields. |
| `scans` | Each scan has a unique `id`, a `sensor`, one-based integer `arrival`, alphabet size `alphabet`, a list of zero-based ordered `marks` and a table `models[epoch_name][state_label]`. A recorded empty list has a void likelihood. An absent scan contributes no factor. |
| `clocks` | A finite list of scenarios, each with a distinct `name`, a `probability` and an `acquisitions` map from every scan ID to its physical epoch name. Every scenario must place each acquisition no later than its arrival, with at most one scan per sensor per epoch. |

The clock prior is independent of the physical path. Its entries can encode correlated offsets across sensors and reports. The observations are conditionally independent given clock and physical history. State labels must preserve any additional dependence relevant to the likelihood or transition. If availability or delay carries information beyond this law, the model needs that factor before the certificate can be applied. An identifier check alone cannot establish independence.

For a late report, provide the entire updated list and joint clock law. The calculation replays by physical time, applying the transition once and multiplying all simultaneous scan likelihoods. Arrival order has no independent likelihood. Changing the input order changes the request digest. The posterior is invariant to permutation of the scan list.

Each state model supplies an `objects` list, a `clutter_count` law and a `clutter_mark` law. The list length equals the current state cardinality. Each object has a unique local `id`, a `detection` probability and a categorical `mark` law. A finite count law assigns probabilities from zero upwards. Alternatively `clutter_count` can contain one field `poisson_rate` with rational value in $[0,32]$. Mark and count laws use arrays. Probability entries and clock weights can also be boxes with `lower`, `nominal`, and `upper` entries in increasing order. Each nominal law must sum to one. Endpoints enclose every normalized law consistent with the boxes and the stipulated factorization.

## Association and count likelihood

Given a state, each detected object produces one mark. Clutter independently produces a random number of iid marks. The observed list is a uniform random permutation of all these emissions. For a list $y$ of length $m$, each position is assigned to clutter or a distinct detected object. Write $c$ for the number of clutter origins, $D$ for the detected objects, $v_c$ for the clutter count probability, $q$ for its mark law and $p_i,f_i$ for the object parameters. An assignment $a$ contributes

$$
w(a,y)=\frac{c!}{m!}v_c
 \prod_{j:a_j=0}q(y_j)
 \prod_{j:a_j=i>0}p_i f_i(y_j)
 \prod_{i\notin D}(1-p_i).
$$

Exactly $c!$ permutations place the labelled detections at the prescribed indices. Each of the $m!$ permutations is equiprobable, even with repeated mark values. Summing over assignments and lists recovers unit mass by the generative construction. Origin zero becomes JSON null in the result. The ordered-list convention matters when supplying a sensor law.

For a Poisson rate $r$, take $N=2^{128}$. The inequalities $1-z\le e^{-z}\le(1+z)^{-1}$ for $z=r/N$ give

$$
 (1-r/N)^N\le e^{-r}\le(1+r/N)^{-N}.
$$

Both bases are nonnegative. Round them outward on a 320-bit fractional grid, repeat squaring with outward rounding 128 times, and round outward on a 160-bit grid. Multiplication by $r/j$ propagates the endpoints to count $j$. Only counts through $m$ can contribute. A valid nominal count distribution uses the lower endpoints up to count 24 and places its remaining probability at count 25. This gives simultaneous nominal weights for every admitted scan length. The target retains the Poisson law and its interval throughout.

For a given scan, a prefix needs only the occupied object subset to determine its remaining choices and terminal miss and count factors. Sum every prefix weight by subset, including branches with zero nominal weight and positive upper endpoint. Separately keep the $K$ highest nominal prefixes per subset, breaking ties by index sequence. Every discarded positive prefix has $K$ alternatives with identical continuation options and at least its weight. The final top $K$ assignments are therefore exact under the nominal scan law. The same replacement argument applies to the best $B$ complete histories per current state and clock, conditional on the selected assignments and masks. It avoids prematurely dropping a low-probability state that a later observation strongly favours.

## Error transport and scope

Multiply lower and upper nonnegative factors independently, using $[1-p^+,1-p^-]$ for a miss. Endpoint sums use all origins, states, transitions and clock hypotheses. Forward and backward products must equal the corresponding total at every epoch. A second forward pass uses the selected local assignments only, before any physical mask or path selection. For either selected set, subtract the endpoint sums from the corresponding full sums. The [finite event inequality](../DEV60_JOINT.md) converts these complementary totals to posterior omission intervals. These two loss measures overlap.

Let $H$ be the full upper evidence and $l_x$ the lower unnormalized mass of a retained complete history. Let $q_x$ denote its unnormalized approximate weight, with $R=\sum_{x\in S} q_x$ on the final beam $S$. Positive lower evidence and $R>0$ are required. The single common denominator gives

$$
 d_{\mathrm{TV}}(P,Q) = \sum_{x\in S}(Q_x-P_x)_+
 \le \frac{\sum_{x\in S}(q_x H-l_x R)_+}{RH}.
$$

Point factors make this equality exact. When the nominal weights also agree with the point target before pruning, TV equals final omitted mass. External parameter validity, coverage of a physical sensor, population transition design, continuous transport and equivalence to a production solver remain outside this result. A clock law with a finite number of cases needs independent justification for the intended application.

Limits include 128 physical epochs, 128 scans, 16 clock hypotheses, 12 objects per observed state, 24 marks per scan, 256 assignments per state and scan, 1,024 paths, 65,536 requested output coordinates, a 16,384-entry frontier bound and 500,000 budgeted expansion units. The inherited 512-bit input, 4,096-bit arithmetic and 2 MiB input limits also apply. The expansion counter is a deterministic algorithmic guard. It provides no wall-clock or memory reservation.

## Independent checks

The three-epoch example has two clock hypotheses, three scans, a repeated mark, an observed empty list and 107 positive complete histories. Direct enumeration gives evidence $1540033/388800000$ and changes the early clock probability from $1/3$ to $355646/1540033$.

| Per-scan width | Path width | Paths returned | Exact TV |
| ---: | ---: | ---: | ---: |
| 1 | 1,024 | 16 | 4540805/13860297 |
| 2 | 1,024 | 51 | 579955/4620099 |
| 16 | 5 | 5 | 503233/1540033 |
| 16 | 1,024 | 107 | 0 |

The tests independently generate emissions and permute their marks. They also exercise 16 joint parameter choices inside interval boxes, five Poisson rates from zero to 32, a zero-nominal branch, masks, arrival-order invariance, malformed laws, resource refusals and a 128-epoch chain with $2^{128}$ histories.

From the repository root, use a fresh path for the checked edition.

```sh
export FFBBP_DEV61_SOURCE="$(mktemp -d)/source"
python -I -B verification/dev61/edition.py --stage "$FFBBP_DEV61_SOURCE"
python -I -B verification/dev61/tests/test_bounds.py -v
```
