# FFBBP documentation

[Install](INSTALL.md) · [Run the example](QUICKSTART.md) · [Architecture](architecture.md) · [Specification](specification/README.md) · [Evidence](../verification/dev62/README.md) · [History](history/README.md)

**Start with the two-epoch example.** Two sensors report on the same population. You can inspect how FFBBP assigns probability to different physical states and groupings, then reconstruct the result using the saved observations. The [quickstart](QUICKSTART.md) explains what to compare. It uses synthetic data and runs without model weights. The [executable examples](examples/verify.py) include checks for this replay, late corrections, count probabilities and smoothing.

## Choose a route

| Goal | Start here | What to check |
|---|---|---|
| Run FFBBP for the first time | [Installation](INSTALL.md) and [quickstart](QUICKSTART.md) | The installed package, output files and replay agree in the same environment. |
| Adapt an example | [Model families](MODEL_FAMILIES.md), [source admission](SOURCE_ADMISSION.md) and [API](API.md) | The model defines what an observation means, which inputs can share evidence and how to represent missing reports. |
| Examine a mathematical claim | [Architecture](architecture.md) and [mathematical specification](specification/README.md) | Identify the target distribution, assumptions, error measure and scope of any formal result. |
| Reproduce a result | [Reproduction guide](REPRODUCE.md) and [verification records](../verification/dev62/README.md) | Match the source revision, numerical environment, input selection and denominator. |
| Review the research | [Manuscript guide](../paper/README.md), [scientific validation](SCIENTIFIC_VALIDATION.md) and [research status](../RESEARCH_STATUS.md) | Check which conclusions follow from the evidence and which still require an independent study. |
| Maintain a checkout | [Build and verification](architecture.md#how-the-package-is-built), [security profile](SECURITY_PROFILE.md) and [release review](../release/README.md) | Preserve pinned inputs, reproduce installed behavior and check the permitted scope of each asset. |

## Which source am I running?

DEV62 documents the DEV61 research runtime. Install from the **repository root**. The [build backend](../verification/dev61/ffbbp_backend.py) assembles the checked edition in a temporary directory. Installing directly from `runtime/source/` selects an earlier package. Adding it to `PYTHONPATH` can also hide the installed edition.

From a directory outside the checkout, use the Python interpreter in your activated environment to check the package identity and import location.

```bash
python -I -B -c "from importlib.metadata import version; import ffbbp; print(version('ffbbp-runtime')); print(ffbbp.__file__)"
```

The version should be `2.0.0.post2.dev61+build20261215`. The path should point into the installed environment. See the [build manifest](../verification/dev61/source.json) for the corresponding source identity.

## Reading earlier work

The [history index](history/README.md) links to the original proof records, research editions and earlier installation instructions at their reviewed revisions. Historical records use the word “current” relative to their own date. For the selected edition and its limitations, use [research status](../RESEARCH_STATUS.md).

[Back to the project](../README.md)
