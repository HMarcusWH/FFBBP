# E3 continuous Gaussian multi-sensor examples

All records are synthetic and bounded. Source digests are synthetic fixture IDs; they do not authenticate sensors or third parties. The example observation model assumes conditional sensor independence and point targets.

Run the four CLI commands in `docs/E3_GAUSSIAN_MULTISENSOR_JANOSSY_AND_CLOCK_MILESTONE.md` using the supplied model/epochs/field path. `out_of_sequence_arrivals.json` deliberately orders later events before earlier ones; the replay reanalyzes the full horizon instead of applying a fake transition. `clock_joint_hypotheses.json` has an event whose clock interval overlaps two epochs; its two *joint assignments* have prior probabilities .3 and .7, not inferred from the observed marks.
