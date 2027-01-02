# Identification codes of the area HPC

What the area covers: the scripts at the top of `hpc/`. The rules are in the index, `specs/REGISTER.md`.

Adopted: 2027-01-02, commit 5b3d3418, decision D-373

## 1. Codes in force

| Code | What it names | Statement | Where | Fingerprint | Since | Block |
|---|---|---|---|---|---|---|
| HPC-BOOTSTRAPPAIRED-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/bootstrap_paired.py`, `<module>` | 6f7788bd80efc94e | 2027-01-02, 5b3d3418 | C2 |
| HPC-BOOTSTRAPPAIRED-RESULT-CLASS-01 | the class `Result`: its own statements | not yet stated | `hpc/bootstrap_paired.py`, `Result.<class>` | 576b4977ad6f596c | 2027-01-02, 5b3d3418 | C2 |
| HPC-BOOTSTRAPPAIRED-RESULT-GETATTR-01 | the method `Result.__getattr__` | not yet stated | `hpc/bootstrap_paired.py`, `Result.__getattr__` | 2602bfef245ec70d | 2027-01-02, 5b3d3418 | C2 |
| HPC-BOOTSTRAPPAIRED-RESULT-SETATTR-01 | the method `Result.__setattr__` | not yet stated | `hpc/bootstrap_paired.py`, `Result.__setattr__` | 84bd3062b10df1d1 | 2027-01-02, 5b3d3418 | C2 |
| HPC-BOOTSTRAPPAIRED-ASFINITEVECTOR-01 | the function `_as_finite_vector` | not yet stated | `hpc/bootstrap_paired.py`, `_as_finite_vector` | 8dc4b78b1ee62e11 | 2027-01-02, 5b3d3418 | C2 |
| HPC-BOOTSTRAPPAIRED-GROUPSSTRUCT-01 | the function `_groups_struct` | not yet stated | `hpc/bootstrap_paired.py`, `_groups_struct` | e8646614144fe5fc | 2027-01-02, 5b3d3418 | C2 |
| HPC-BOOTSTRAPPAIRED-CHECKCOMMON-01 | the function `_check_common` | not yet stated | `hpc/bootstrap_paired.py`, `_check_common` | 50e289de1ae37bbb | 2027-01-02, 5b3d3418 | C2 |
| HPC-BOOTSTRAPPAIRED-PAIREDBOOTSTRAP-01 | the function `paired_bootstrap` | not yet stated | `hpc/bootstrap_paired.py`, `paired_bootstrap` | 8865f7fd54f4107e | 2027-01-02, 5b3d3418 | C2 |
| HPC-BOOTSTRAPPAIRED-INTRACLASSCORRELATION-01 | the function `intraclass_correlation` | not yet stated | `hpc/bootstrap_paired.py`, `intraclass_correlation` | 2ea6692d6492b045 | 2027-01-02, 5b3d3418 | C2 |
| HPC-BOOTSTRAPPAIRED-TAILSHARE-01 | the function `tail_share` | not yet stated | `hpc/bootstrap_paired.py`, `tail_share` | 97b6fe72dc2a2190 | 2027-01-02, 5b3d3418 | C2 |
| HPC-BOOTSTRAPPAIRED-COMPARESCHEMES-01 | the function `compare_schemes` | not yet stated | `hpc/bootstrap_paired.py`, `compare_schemes` | dd916d914c799fe5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-BOOTSTRAPPAIRED-F-01 | the function `_f` | not yet stated | `hpc/bootstrap_paired.py`, `_f` | e440c50d925a5d6e | 2027-01-02, 5b3d3418 | C2 |
| HPC-BOOTSTRAPPAIRED-FORMATCOMPARISON-01 | the function `format_comparison` | not yet stated | `hpc/bootstrap_paired.py`, `format_comparison` | f6989f3384c0fe07 | 2027-01-02, 5b3d3418 | C2 |
| HPC-BOOTSTRAPPAIRED-BUILDPARSER-01 | the function `build_parser` | not yet stated | `hpc/bootstrap_paired.py`, `build_parser` | 717aee6ad5e43a7e | 2027-01-02, 5b3d3418 | C2 |
| HPC-BOOTSTRAPPAIRED-MAIN-01 | the function `main` | not yet stated | `hpc/bootstrap_paired.py`, `main` | 3707f1c85d9f550c | 2027-01-02, 5b3d3418 | C2 |
| HPC-BUILDACTIVITYTABLE-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/build_activity_table.py`, `<module>` | 27d0359d0cfa3242 | 2027-01-02, 5b3d3418 | C2 |
| HPC-BUILDACTIVITYTABLE-INDEXMEATREE-01 | the function `_index_mea_tree` | not yet stated | `hpc/build_activity_table.py`, `_index_mea_tree` | 2bd53fb2af851536 | 2027-01-02, 5b3d3418 | C2 |
| HPC-BUILDACTIVITYTABLE-SIMRATES-01 | the function `sim_rates` | not yet stated | `hpc/build_activity_table.py`, `sim_rates` | 1de31a8a08efc552 | 2027-01-02, 5b3d3418 | C2 |
| HPC-BUILDACTIVITYTABLE-REALRATES-01 | the function `real_rates` | not yet stated | `hpc/build_activity_table.py`, `real_rates` | dd29863760bb840a | 2027-01-02, 5b3d3418 | C2 |
| HPC-BUILDACTIVITYTABLE-DESCRIBE-01 | the function `describe` | not yet stated | `hpc/build_activity_table.py`, `describe` | ce04d644f5f52393 | 2027-01-02, 5b3d3418 | C2 |
| HPC-BUILDACTIVITYTABLE-MAIN-01 | the function `main` | not yet stated | `hpc/build_activity_table.py`, `main` | dec5a95e99d48d68 | 2027-01-02, 5b3d3418 | C2 |
| HPC-CHECKENV-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/check_env.py`, `<module>` | 86db09c9a61957d4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-CHECKENV-REPORT-01 | the function `report` | not yet stated | `hpc/check_env.py`, `report` | 0522404ec6b9b8c3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-CHECKENV-MAIN-01 | the function `main` | not yet stated | `hpc/check_env.py`, `main` | 395933690f53a520 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEDATA-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/gate_data.py`, `<module>` | e77f0ef8f79f652e | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEDATA-ARM-CLASS-01 | the class `Arm`: its own statements | not yet stated | `hpc/gate_data.py`, `Arm.<class>` | 2eb4bcaffa5cca4f | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEDATA-ARM-N-01 | the method `Arm.n` | not yet stated | `hpc/gate_data.py`, `Arm.n` | f77dc097895dd214 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEDATA-ARM-E-01 | the method `Arm.E` | not yet stated | `hpc/gate_data.py`, `Arm.E` | b28da405083bdaf4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEDATA-ORDEREDCOLS-01 | the function `_ordered_cols` | not yet stated | `hpc/gate_data.py`, `_ordered_cols` | 415682f75af87900 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEDATA-READCOLUMNS-01 | the function `_read_columns` | not yet stated | `hpc/gate_data.py`, `_read_columns` | 9d3118ffb8c91683 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEDATA-READIDENT-01 | the function `_read_ident` | not yet stated | `hpc/gate_data.py`, `_read_ident` | 2faf10a5eb344243 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEDATA-LOADREAL-01 | the function `load_real` | not yet stated | `hpc/gate_data.py`, `load_real` | 25ba0e5206d41168 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEDATA-LOADSIM-01 | the function `load_sim` | not yet stated | `hpc/gate_data.py`, `load_sim` | 3d79a81a6557ccbb | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEDATA-TOPOLOGYDIVERSITY-01 | the function `topology_diversity` | not yet stated | `hpc/gate_data.py`, `topology_diversity` | d354cf62342244d6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEDATA-EFFECTIVERANK-01 | the function `effective_rank` | not yet stated | `hpc/gate_data.py`, `effective_rank` | 66a35d4725be528a | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEPLOTS-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/gate_plots.py`, `<module>` | 5c92001d7b8ea29f | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEPLOTS-SAVE-01 | the function `_save` | not yet stated | `hpc/gate_plots.py`, `_save` | 4aba8c545ea9b35b | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEPLOTS-FIGOVERLAP-01 | the function `fig_overlap` | not yet stated | `hpc/gate_plots.py`, `fig_overlap` | e31b332fa6f86e30 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEPLOTS-FIGMARGINALS-01 | the function `fig_marginals` | not yet stated | `hpc/gate_plots.py`, `fig_marginals` | 6be9e30ba10c95b5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEPLOTS-FIGVERDICTS-01 | the function `fig_verdicts` | not yet stated | `hpc/gate_plots.py`, `fig_verdicts` | 40c88edd62916e3b | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEPLOTS-FIGPERGROUP-01 | the function `fig_per_group` | not yet stated | `hpc/gate_plots.py`, `fig_per_group` | 3bae55b91229ec1c | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEPLOTS-FIGMDE-01 | the function `fig_mde` | not yet stated | `hpc/gate_plots.py`, `fig_mde` | 85019f7819847541 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEPLOTS-FIGSPECTRUM-01 | the function `fig_spectrum` | not yet stated | `hpc/gate_plots.py`, `fig_spectrum` | 9cc06200b9959160 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATEPLOTS-MAIN-01 | the function `main` | not yet stated | `hpc/gate_plots.py`, `main` | 60ad469550f5cb94 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATERUN-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/gate_run.py`, `<module>` | cbebd7e15bb073c6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATERUN-JSONABLE-01 | the function `_jsonable` | not yet stated | `hpc/gate_run.py`, `_jsonable` | bc6e147a533f7ca8 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GATERUN-MAIN-01 | the function `main` | not yet stated | `hpc/gate_run.py`, `main` | d5957a76604a2c5d | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/gmm_benchmark.py`, `<module>` | c210d31b6bd99638 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-LOGDETSPD-01 | the function `_logdet_spd` | not yet stated | `hpc/gmm_benchmark.py`, `_logdet_spd` | 9fb03db4cc0b1707 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-MVNLOGPDF-01 | the function `_mvn_logpdf` | not yet stated | `hpc/gmm_benchmark.py`, `_mvn_logpdf` | ef266289c68ee470 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-LOGNORMALISE-01 | the function `_log_normalise` | not yet stated | `hpc/gmm_benchmark.py`, `_log_normalise` | 72839638cb898f0d | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMPOSTERIOR-CLASS-01 | the class `GMMPosterior`: its own statements | not yet stated | `hpc/gmm_benchmark.py`, `GMMPosterior.<class>` | 4056d3874a123a1f | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMPOSTERIOR-NCOMPONENTS-01 | the method `GMMPosterior.n_components` | not yet stated | `hpc/gmm_benchmark.py`, `GMMPosterior.n_components` | 4cb38bbbb9780c3e | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMPOSTERIOR-NDIM-01 | the method `GMMPosterior.n_dim` | not yet stated | `hpc/gmm_benchmark.py`, `GMMPosterior.n_dim` | ec5d1b7be955687e | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMPOSTERIOR-LOGPROB-01 | the method `GMMPosterior.log_prob` | not yet stated | `hpc/gmm_benchmark.py`, `GMMPosterior.log_prob` | 513078acfcd3e156 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMPOSTERIOR-SAMPLE-01 | the method `GMMPosterior.sample` | not yet stated | `hpc/gmm_benchmark.py`, `GMMPosterior.sample` | 56c44864b445b2c7 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMPOSTERIOR-MEAN-01 | the method `GMMPosterior.mean` | not yet stated | `hpc/gmm_benchmark.py`, `GMMPosterior.mean` | 4a0619e7226b7b5f | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMPOSTERIOR-COV-01 | the method `GMMPosterior.cov` | not yet stated | `hpc/gmm_benchmark.py`, `GMMPosterior.cov` | bddf1481dfa9fe52 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMPOSTERIOR-ASSIGN-01 | the method `GMMPosterior.assign` | not yet stated | `hpc/gmm_benchmark.py`, `GMMPosterior.assign` | 7af00da528fc77d7 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMPOSTERIOR-MINPAIRWISESEPARATION-01 | the method `GMMPosterior.min_pairwise_separation` | not yet stated | `hpc/gmm_benchmark.py`, `GMMPosterior.min_pairwise_separation` | 10fc4d16ea78911d | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMBENCHMARK-CLASS-01 | the class `GMMBenchmark`: its own statements | not yet stated | `hpc/gmm_benchmark.py`, `GMMBenchmark.<class>` | f1821b33723182c5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMBENCHMARK-INIT-01 | the method `GMMBenchmark.__init__` | not yet stated | `hpc/gmm_benchmark.py`, `GMMBenchmark.__init__` | 1ee8d7c36b9ce80b | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMBENCHMARK-PRIORSAMPLE-01 | the method `GMMBenchmark.prior_sample` | not yet stated | `hpc/gmm_benchmark.py`, `GMMBenchmark.prior_sample` | 20429b4b231aea21 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMBENCHMARK-PRIORLOGPROB-01 | the method `GMMBenchmark.prior_log_prob` | not yet stated | `hpc/gmm_benchmark.py`, `GMMBenchmark.prior_log_prob` | 5196d778b1a709f1 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMBENCHMARK-TORCHPRIOR-01 | the method `GMMBenchmark.torch_prior` | not yet stated | `hpc/gmm_benchmark.py`, `GMMBenchmark.torch_prior` | 21e15b20f1d7ba25 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMBENCHMARK-SIMULATE-01 | the method `GMMBenchmark.simulate` | not yet stated | `hpc/gmm_benchmark.py`, `GMMBenchmark.simulate` | 483c7d6d6f1ed9bc | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMBENCHMARK-LOGLIKELIHOOD-01 | the method `GMMBenchmark.log_likelihood` | not yet stated | `hpc/gmm_benchmark.py`, `GMMBenchmark.log_likelihood` | d079d3c33f191fc2 | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMBENCHMARK-POSTERIOR-01 | the method `GMMBenchmark.posterior` | not yet stated | `hpc/gmm_benchmark.py`, `GMMBenchmark.posterior` | b0fb02787c5c8b3a | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-GMMBENCHMARK-DESCRIBE-01 | the method `GMMBenchmark.describe` | not yet stated | `hpc/gmm_benchmark.py`, `GMMBenchmark.describe` | 4b4ff1df886f575e | 2027-01-02, 5b3d3418 | C2 |
| HPC-GMMBENCHMARK-REFERENCEPOSTERIORBYIMPORTANCE-01 | the function `reference_posterior_by_importance` | not yet stated | `hpc/gmm_benchmark.py`, `reference_posterior_by_importance` | ca14b8f6cce54cef | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_contract.py`, `<module>` | 8711ef5981b25c02 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-CLASS-01 | the class `Contract`: its own statements | not yet stated | `hpc/npe_contract.py`, `Contract.<class>` | 2a6814e5b02850bc | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-P-01 | the method `Contract.p` | not yet stated | `hpc/npe_contract.py`, `Contract.p` | fe477c88f04457e3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-LOGMASK-01 | the method `Contract.log_mask` | not yet stated | `hpc/npe_contract.py`, `Contract.log_mask` | ddc50dda6694cb18 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-LOW-01 | the method `Contract.low` | not yet stated | `hpc/npe_contract.py`, `Contract.low` | d6277021def5d6f4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-HIGH-01 | the method `Contract.high` | not yet stated | `hpc/npe_contract.py`, `Contract.high` | 60b726b8c1792640 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-THETACOLUMNS-01 | the method `Contract.theta_columns` | not yet stated | `hpc/npe_contract.py`, `Contract.theta_columns` | 8d8653adc57d1b1d | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-ZCOLUMNS-01 | the method `Contract.z_columns` | not yet stated | `hpc/npe_contract.py`, `Contract.z_columns` | 84626a732843dff6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-TONATURAL-01 | the method `Contract.to_natural` | not yet stated | `hpc/npe_contract.py`, `Contract.to_natural` | 90b7e9f1d321263c | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-TOINFERENCE-01 | the method `Contract.to_inference` | not yet stated | `hpc/npe_contract.py`, `Contract.to_inference` | 5bb276feed04bc97 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-BOUNDSNATURAL-01 | the method `Contract.bounds_natural` | not yet stated | `hpc/npe_contract.py`, `Contract.bounds_natural` | 5f1b87eb2f181d60 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-PRIOR-01 | the method `Contract.prior` | not yet stated | `hpc/npe_contract.py`, `Contract.prior` | 2b581d02da4f5035 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-FROMSIDECAR-01 | the method `Contract.from_sidecar` | not yet stated | `hpc/npe_contract.py`, `Contract.from_sidecar` | 48ed25d2a12d1ce3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-FROMDICT-01 | the method `Contract.from_dict` | not yet stated | `hpc/npe_contract.py`, `Contract.from_dict` | 3b6c1012391f2943 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-TODICT-01 | the method `Contract.to_dict` | not yet stated | `hpc/npe_contract.py`, `Contract.to_dict` | 7947760c7666ed37 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACT-VALIDATE-01 | the method `Contract.validate` | not yet stated | `hpc/npe_contract.py`, `Contract.validate` | c1fd2638ead02052 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-VALIDATIONREPORT-CLASS-01 | the class `ValidationReport`: its own statements | not yet stated | `hpc/npe_contract.py`, `ValidationReport.<class>` | 0e751f9024147230 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-VALIDATIONREPORT-OK-01 | the method `ValidationReport.ok` | not yet stated | `hpc/npe_contract.py`, `ValidationReport.ok` | f0d6c62e9ac54437 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-VALIDATIONREPORT-RAISEIFFAILED-01 | the method `ValidationReport.raise_if_failed` | not yet stated | `hpc/npe_contract.py`, `ValidationReport.raise_if_failed` | 8f3a18eb2fd4d220 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-VALIDATIONREPORT-SUMMARY-01 | the method `ValidationReport.summary` | not yet stated | `hpc/npe_contract.py`, `ValidationReport.summary` | 2a616138b2237ca3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-VALIDATEARRAYS-01 | the function `validate_arrays` | not yet stated | `hpc/npe_contract.py`, `validate_arrays` | bb81cf81432f3b3c | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-SIDECARPATHFOR-01 | the function `_sidecar_path_for` | not yet stated | `hpc/npe_contract.py`, `_sidecar_path_for` | 09f82ed471763e6a | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-LOADSHARD-01 | the function `load_shard` | not yet stated | `hpc/npe_contract.py`, `load_shard` | ad707ecc0a125b3f | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-CONTRACTSCOMPATIBLE-01 | the function `_contracts_compatible` | not yet stated | `hpc/npe_contract.py`, `_contracts_compatible` | 5ce9437d441ae76f | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-LOADSHARDS-01 | the function `load_shards` | not yet stated | `hpc/npe_contract.py`, `load_shards` | 4c853739b327e1ff | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPECONTRACT-MAKESYNTHETICSHARD-01 | the function `make_synthetic_shard` | not yet stated | `hpc/npe_contract.py`, `make_synthetic_shard` | 1438b4cdd0930a7e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_diagnostics.py`, `<module>` | 9b80949d7a49ceca | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-SAMPLEPOSTERIORS-01 | the function `sample_posteriors` | not yet stated | `hpc/npe_diagnostics.py`, `sample_posteriors` | 0ea5c4a5e3e7dca3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-POSTERIORLOGPROBS-01 | the function `posterior_log_probs` | not yet stated | `hpc/npe_diagnostics.py`, `posterior_log_probs` | 901706c612d85bb9 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-MMDRESULT-CLASS-01 | the class `MMDResult`: its own statements | not yet stated | `hpc/npe_diagnostics.py`, `MMDResult.<class>` | ed8b1c390d50e120 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-MMDRESULT-REJECTS-01 | the method `MMDResult.rejects` | not yet stated | `hpc/npe_diagnostics.py`, `MMDResult.rejects` | e80479d561991752 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-MMDRESULT-SUMMARY-01 | the method `MMDResult.summary` | not yet stated | `hpc/npe_diagnostics.py`, `MMDResult.summary` | 5c11ea48c3632175 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-MEDIANBANDWIDTH-01 | the function `_median_bandwidth` | not yet stated | `hpc/npe_diagnostics.py`, `_median_bandwidth` | 4868d7f8f95f35e2 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-SQDIST-01 | the function `_sqdist` | not yet stated | `hpc/npe_diagnostics.py`, `_sqdist` | c122f57f9282a219 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-MMD2BIASED-01 | the function `mmd2_biased` | not yet stated | `hpc/npe_diagnostics.py`, `mmd2_biased` | 605b40dff607af5d | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-GEODESICNN-01 | the function `_geodesic_nn` | not yet stated | `hpc/npe_diagnostics.py`, `_geodesic_nn` | fb270aed06c79ec4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-EMBEDDINGOVERLAP-01 | the function `embedding_overlap` | not yet stated | `hpc/npe_diagnostics.py`, `embedding_overlap` | 439006bc27d91ce9 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-RANKRESULT-CLASS-01 | the class `RankResult`: its own statements | not yet stated | `hpc/npe_diagnostics.py`, `RankResult.<class>` | f1f901b940077be2 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-RANKRESULT-PASSES-01 | the method `RankResult.passes` | not yet stated | `hpc/npe_diagnostics.py`, `RankResult.passes` | 1f6a243542f67e08 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-RANKRESULT-SUMMARY-01 | the method `RankResult.summary` | not yet stated | `hpc/npe_diagnostics.py`, `RankResult.summary` | 4eb87cc6fb0a0442 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-RANKUNIFORMITY-01 | the function `_rank_uniformity` | not yet stated | `hpc/npe_diagnostics.py`, `_rank_uniformity` | 5833fbe1db69eacc | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-FAMILYRESULT-CLASS-01 | the class `FamilyResult`: its own statements | not yet stated | `hpc/npe_diagnostics.py`, `FamilyResult.<class>` | 97a45a03d53a2dfe | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-FAMILYRESULT-NREJECTED-01 | the method `FamilyResult.n_rejected` | not yet stated | `hpc/npe_diagnostics.py`, `FamilyResult.n_rejected` | cc801a9c6291d8ad | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-FAMILYRESULT-PASSES-01 | the method `FamilyResult.passes` | not yet stated | `hpc/npe_diagnostics.py`, `FamilyResult.passes` | c4fa10aa062994aa | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-FAMILYRESULT-SUMMARY-01 | the method `FamilyResult.summary` | not yet stated | `hpc/npe_diagnostics.py`, `FamilyResult.summary` | 82f99e53e7853c15 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-HOLMBONFERRONI-01 | the function `holm_bonferroni` | not yet stated | `hpc/npe_diagnostics.py`, `holm_bonferroni` | 11820e4e8c742725 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-FAMILYVERDICT-01 | the function `family_verdict` | not yet stated | `hpc/npe_diagnostics.py`, `family_verdict` | bbb6470be08dfe4f | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-SIMULATIONBASEDCALIBRATION-01 | the function `simulation_based_calibration` | not yet stated | `hpc/npe_diagnostics.py`, `simulation_based_calibration` | 7e75e160da7deddf | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-EXPECTEDCOVERAGE-01 | the function `expected_coverage` | not yet stated | `hpc/npe_diagnostics.py`, `expected_coverage` | d24f29ac167b308c | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-MAKEBILINEARTESTQUANTITY-01 | the function `make_bilinear_test_quantity` | not yet stated | `hpc/npe_diagnostics.py`, `make_bilinear_test_quantity` | b58311a88e92c528 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-DATADEPENDENTSBC-01 | the function `data_dependent_sbc` | not yet stated | `hpc/npe_diagnostics.py`, `data_dependent_sbc` | 82cb1f4ece84c8eb | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-TARPRESULT-CLASS-01 | the class `TARPResult`: its own statements | not yet stated | `hpc/npe_diagnostics.py`, `TARPResult.<class>` | 2c54b9000f54a4aa | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-TARPRESULT-PASSES-01 | the method `TARPResult.passes` | not yet stated | `hpc/npe_diagnostics.py`, `TARPResult.passes` | 62d94ac98eba3064 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-TARPRESULT-SUMMARY-01 | the method `TARPResult.summary` | not yet stated | `hpc/npe_diagnostics.py`, `TARPResult.summary` | 2de053b9e29d8e5c | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-TARP-01 | the function `tarp` | not yet stated | `hpc/npe_diagnostics.py`, `tarp` | ddd0219f939c4484 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-CONTRACTIONRESULT-CLASS-01 | the class `ContractionResult`: its own statements | not yet stated | `hpc/npe_diagnostics.py`, `ContractionResult.<class>` | 13ea7dd7a0979bc3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-CONTRACTIONRESULT-SUMMARY-01 | the method `ContractionResult.summary` | not yet stated | `hpc/npe_diagnostics.py`, `ContractionResult.summary` | 8b84d4b7d1ea6c9e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-POSTERIORCONTRACTION-01 | the function `posterior_contraction` | not yet stated | `hpc/npe_diagnostics.py`, `posterior_contraction` | 394e0071bb672cef | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-INFORMATIONSPECTRUM-01 | the function `information_spectrum` | not yet stated | `hpc/npe_diagnostics.py`, `information_spectrum` | 02d40f7c195faf0c | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEDIAGNOSTICS-DIAGNOSTICREPORT-01 | the function `diagnostic_report` | not yet stated | `hpc/npe_diagnostics.py`, `diagnostic_report` | 5a31b0b6f797abc1 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_local.py`, `<module>` | 11376dfa354ba8f2 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-HPDVALUES-01 | the function `hpd_values` | not yet stated | `hpc/npe_local.py`, `hpd_values` | bdb780d3090c9308 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-SINGLEDRAWPEROBSERVATION-01 | the function `single_draw_per_observation` | not yet stated | `hpc/npe_local.py`, `single_draw_per_observation` | a4f95ba90c80928a | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-BENJAMINIHOCHBERG-01 | the function `benjamini_hochberg` | not yet stated | `hpc/npe_local.py`, `benjamini_hochberg` | 4f6771135652969d | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALFAMILYRESULT-CLASS-01 | the class `LocalFamilyResult`: its own statements | not yet stated | `hpc/npe_local.py`, `LocalFamilyResult.<class>` | d5678973322fd569 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALFAMILYRESULT-PASSES-01 | the method `LocalFamilyResult.passes` | not yet stated | `hpc/npe_local.py`, `LocalFamilyResult.passes` | d3b0a407d9786416 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALFAMILYRESULT-DISAGREE-01 | the method `LocalFamilyResult.disagree` | not yet stated | `hpc/npe_local.py`, `LocalFamilyResult.disagree` | 10c2d758c7b8e1d6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALFAMILYRESULT-SUMMARY-01 | the method `LocalFamilyResult.summary` | not yet stated | `hpc/npe_local.py`, `LocalFamilyResult.summary` | fc81b529c8d66820 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALFAMILYVERDICT-01 | the function `local_family_verdict` | not yet stated | `hpc/npe_local.py`, `local_family_verdict` | 84d7a8c941fa0d64 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALCOVERAGERESULT-CLASS-01 | the class `LocalCoverageResult`: its own statements | not yet stated | `hpc/npe_local.py`, `LocalCoverageResult.<class>` | 3ccc8faf12e22bed | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALCOVERAGERESULT-REJECTED-01 | the method `LocalCoverageResult.rejected` | not yet stated | `hpc/npe_local.py`, `LocalCoverageResult.rejected` | e857310242149477 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALCOVERAGERESULT-PASSES-01 | the method `LocalCoverageResult.passes` | not yet stated | `hpc/npe_local.py`, `LocalCoverageResult.passes` | 8e643d74e94ae78f | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALCOVERAGERESULT-FAMILY-01 | the method `LocalCoverageResult.family` | not yet stated | `hpc/npe_local.py`, `LocalCoverageResult.family` | 9c0712089469ffb6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALCOVERAGERESULT-SHAPEAT-01 | the method `LocalCoverageResult.shape_at` | not yet stated | `hpc/npe_local.py`, `LocalCoverageResult.shape_at` | 6d831d437d0a9765 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALCOVERAGERESULT-SUMMARY-01 | the method `LocalCoverageResult.summary` | not yet stated | `hpc/npe_local.py`, `LocalCoverageResult.summary` | e08e503b48153213 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALCOVERAGETEST-01 | the function `local_coverage_test` | not yet stated | `hpc/npe_local.py`, `local_coverage_test` | 2f5e63e01b39ce64 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALC2STRESULT-CLASS-01 | the class `LocalC2STResult`: its own statements | not yet stated | `hpc/npe_local.py`, `LocalC2STResult.<class>` | c2cd62e0c1a9e6ec | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALC2STRESULT-REJECTED-01 | the method `LocalC2STResult.rejected` | not yet stated | `hpc/npe_local.py`, `LocalC2STResult.rejected` | e857310242149477 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALC2STRESULT-PASSES-01 | the method `LocalC2STResult.passes` | not yet stated | `hpc/npe_local.py`, `LocalC2STResult.passes` | 8e643d74e94ae78f | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALC2STRESULT-FAMILY-01 | the method `LocalC2STResult.family` | not yet stated | `hpc/npe_local.py`, `LocalC2STResult.family` | 9c0712089469ffb6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALC2STRESULT-SUMMARY-01 | the method `LocalC2STResult.summary` | not yet stated | `hpc/npe_local.py`, `LocalC2STResult.summary` | 7b0631692cc088ae | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-REQUIRELC2ST-01 | the function `_require_lc2st` | not yet stated | `hpc/npe_local.py`, `_require_lc2st` | 05ed1dee05ff4a05 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPELOCAL-LOCALC2ST-01 | the function `local_c2st` | not yet stated | `hpc/npe_local.py`, `local_c2st` | 451089351b5cead7 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_misspec.py`, `<module>` | 3bd399b64e48ccaa | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-SQDIST-01 | the function `_sqdist` | not yet stated | `hpc/npe_misspec.py`, `_sqdist` | 5088536b2b880e1b | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-BANDWIDTHGRID-01 | the function `bandwidth_grid` | not yet stated | `hpc/npe_misspec.py`, `bandwidth_grid` | d55a3c5d6318b977 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-SELFTERM-01 | the function `_self_term` | not yet stated | `hpc/npe_misspec.py`, `_self_term` | 4c0ba5a99a96a449 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-MMD2MULTISCALE-01 | the function `mmd2_multiscale` | not yet stated | `hpc/npe_misspec.py`, `mmd2_multiscale` | 3444802d8ea88208 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-GATERESULT-CLASS-01 | the class `GateResult`: its own statements | not yet stated | `hpc/npe_misspec.py`, `GateResult.<class>` | 951fa31aafadf5aa | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-GATERESULT-PASSES-01 | the method `GateResult.passes` | not yet stated | `hpc/npe_misspec.py`, `GateResult.passes` | 46df8b40a9333382 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-GATERESULT-FAMILY-01 | the method `GateResult.family` | not yet stated | `hpc/npe_misspec.py`, `GateResult.family` | ffb0ca22e6be701c | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-GATERESULT-SUMMARY-01 | the method `GateResult.summary` | not yet stated | `hpc/npe_misspec.py`, `GateResult.summary` | 3907fc1f5e451ea5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-PVALUE-01 | the function `_pvalue` | not yet stated | `hpc/npe_misspec.py`, `_pvalue` | 3e9c6685acbab6f9 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-ONEGATE-01 | the function `_one_gate` | not yet stated | `hpc/npe_misspec.py`, `_one_gate` | b453db2d60a18f6b | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-MISSPECIFICATIONGATE-01 | the function `misspecification_gate` | not yet stated | `hpc/npe_misspec.py`, `misspecification_gate` | 25c2555018f90cfb | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-MINIMUMDETECTABLESHIFT-01 | the function `minimum_detectable_shift` | not yet stated | `hpc/npe_misspec.py`, `minimum_detectable_shift` | 8247a36a37d0ea35 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-GROUPSFROMTABLE-01 | the function `groups_from_table` | not yet stated | `hpc/npe_misspec.py`, `groups_from_table` | 74b6a9baaf9f45b1 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-RUNSPACES-01 | the function `run_spaces` | not yet stated | `hpc/npe_misspec.py`, `run_spaces` | cb43f2eaebe6037d | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-WITNESSRESULT-CLASS-01 | the class `WitnessResult`: its own statements | not yet stated | `hpc/npe_misspec.py`, `WitnessResult.<class>` | 424cc3149aa22038 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-WITNESSRESULT-MMD2FROMWITNESS-01 | the method `WitnessResult.mmd2_from_witness` | not yet stated | `hpc/npe_misspec.py`, `WitnessResult.mmd2_from_witness` | 8d1aad5437ebf96e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-WITNESSFUNCTION-01 | the function `witness_function` | not yet stated | `hpc/npe_misspec.py`, `witness_function` | 7dabdc071a6ac0b7 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-PROJECT2D-01 | the function `_project_2d` | not yet stated | `hpc/npe_misspec.py`, `_project_2d` | 4feedab9a9a460b5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-WITNESSMAPS-01 | the function `witness_maps` | not yet stated | `hpc/npe_misspec.py`, `witness_maps` | 187a72609b762d26 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-WITNESSONPOINTS-01 | the function `_witness_on_points` | not yet stated | `hpc/npe_misspec.py`, `_witness_on_points` | 1c1cff2405254c99 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-SAFECORR-01 | the function `_safe_corr` | not yet stated | `hpc/npe_misspec.py`, `_safe_corr` | 89b057b04b3acbe3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-CLASSSPLIT-01 | the function `_class_split` | not yet stated | `hpc/npe_misspec.py`, `_class_split` | 6e070943d8b5197f | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-PLOTSUBSET-01 | the function `_plot_subset` | not yet stated | `hpc/npe_misspec.py`, `_plot_subset` | c88d3f99997d248e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-VIEWWINDOW-01 | the function `_view_window` | not yet stated | `hpc/npe_misspec.py`, `_view_window` | fdb378a17c7f203e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-MARKERSIZE-01 | the function `_marker_size` | not yet stated | `hpc/npe_misspec.py`, `_marker_size` | 7c94d65907d9f339 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-GRID2D-01 | the function `_grid_2d` | not yet stated | `hpc/npe_misspec.py`, `_grid_2d` | dcf45cbd3be06fcf | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-FIELDNW-01 | the function `_field_nw` | not yet stated | `hpc/npe_misspec.py`, `_field_nw` | fc9acfd6570d06ca | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-WITNESSHEATMAPS-01 | the function `witness_heatmaps` | not yet stated | `hpc/npe_misspec.py`, `witness_heatmaps` | f64672e77472eff5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-WITNESSSLICES-01 | the function `witness_slices` | not yet stated | `hpc/npe_misspec.py`, `witness_slices` | e32760311ab4faa4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-MUONPOINTS-01 | the function `_mu_on_points` | not yet stated | `hpc/npe_misspec.py`, `_mu_on_points` | 9398892549dd6355 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-KDE2D-01 | the function `_kde_2d` | not yet stated | `hpc/npe_misspec.py`, `_kde_2d` | c2ea5e1d57ea1797 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-SCOTTH-01 | the function `_scott_h` | not yet stated | `hpc/npe_misspec.py`, `_scott_h` | 0cf8ab3665bb77a9 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-WITNESSKDEMAPS-01 | the function `witness_kde_maps` | not yet stated | `hpc/npe_misspec.py`, `witness_kde_maps` | be5efeea8c97cf9b | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-NULLMAPRESULT-01 | the class `NullMapResult` | not yet stated | `hpc/npe_misspec.py`, `NullMapResult` | 151ad6cc82fa6732 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMISSPEC-WITNESSNULLMAP-01 | the function `witness_null_map` | not yet stated | `hpc/npe_misspec.py`, `witness_null_map` | 2d1ffdc7c6d83cb4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMODEL-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_model.py`, `<module>` | 4b7717e64189760c | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMODEL-NPECONFIG-CLASS-01 | the class `NPEConfig`: its own statements | not yet stated | `hpc/npe_model.py`, `NPEConfig.<class>` | 49299ca8b1685f5c | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMODEL-NPECONFIG-TOJSON-01 | the method `NPEConfig.to_json` | not yet stated | `hpc/npe_model.py`, `NPEConfig.to_json` | ad11a6b6cef17b25 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMODEL-BUILDESTIMATORBUILDER-01 | the function `build_estimator_builder` | not yet stated | `hpc/npe_model.py`, `build_estimator_builder` | 19234146a9726092 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMODEL-ASTENSORS-01 | the function `_as_tensors` | not yet stated | `hpc/npe_model.py`, `_as_tensors` | 000b6d30a48bfb10 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMODEL-TRAINSINGLE-01 | the function `train_single` | not yet stated | `hpc/npe_model.py`, `train_single` | 9d49d9eb2fcb7922 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMODEL-TRAINENSEMBLE-01 | the function `train_ensemble` | not yet stated | `hpc/npe_model.py`, `train_ensemble` | 17febb18997f7538 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMODEL-SAVEENSEMBLE-01 | the function `save_ensemble` | not yet stated | `hpc/npe_model.py`, `save_ensemble` | bf80a9db70e6d09e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEMODEL-LOADENSEMBLE-01 | the function `load_ensemble` | not yet stated | `hpc/npe_model.py`, `load_ensemble` | 96cef2cb70b3ea78 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_plots.py`, `<module>` | 09f66d00c33589ce | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-PLOTSAVAILABLE-01 | the function `plots_available` | not yet stated | `hpc/npe_plots.py`, `plots_available` | 3b3200be7d0a9888 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-MPL-01 | the function `_mpl` | not yet stated | `hpc/npe_plots.py`, `_mpl` | f359b77a42a8574a | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-SAVE-01 | the function `_save` | not yet stated | `hpc/npe_plots.py`, `_save` | 7784e73f90f13fd5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-KSBAND-01 | the function `_ks_band` | not yet stated | `hpc/npe_plots.py`, `_ks_band` | 5152699522a7a68e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-PLOTEMBEDDINGOVERLAP-01 | the function `plot_embedding_overlap` | not yet stated | `hpc/npe_plots.py`, `plot_embedding_overlap` | 5576566610b54cd0 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-ECDFPANEL-01 | the function `_ecdf_panel` | not yet stated | `hpc/npe_plots.py`, `_ecdf_panel` | da04d03672995fbf | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-PLOTSBCECDF-01 | the function `plot_sbc_ecdf` | not yet stated | `hpc/npe_plots.py`, `plot_sbc_ecdf` | 9723c9f914bcdffb | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-PLOTSBCHISTOGRAMS-01 | the function `plot_sbc_histograms` | not yet stated | `hpc/npe_plots.py`, `plot_sbc_histograms` | eaa844fc61e106aa | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-PLOTCOVERAGEPP-01 | the function `plot_coverage_pp` | not yet stated | `hpc/npe_plots.py`, `plot_coverage_pp` | 0a515d9e2d025d47 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-PLOTDATADEPENDENT-01 | the function `plot_data_dependent` | not yet stated | `hpc/npe_plots.py`, `plot_data_dependent` | dc95c6ca1375fe08 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-PLOTTARP-01 | the function `plot_tarp` | not yet stated | `hpc/npe_plots.py`, `plot_tarp` | 91fbf4013aa49597 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-PLOTCONTRACTION-01 | the function `plot_contraction` | not yet stated | `hpc/npe_plots.py`, `plot_contraction` | 7b61af62e2f40b0e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-PLOTINFORMATIONSPECTRUM-01 | the function `plot_information_spectrum` | not yet stated | `hpc/npe_plots.py`, `plot_information_spectrum` | e0206be623721531 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-PLOTRECOVERY-01 | the function `plot_recovery` | not yet stated | `hpc/npe_plots.py`, `plot_recovery` | c7c7e6ca0f97b138 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-PLOTPOSTERIORPAIRS-01 | the function `plot_posterior_pairs` | not yet stated | `hpc/npe_plots.py`, `plot_posterior_pairs` | 762610567da3f000 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-PLOTENSEMBLESPREAD-01 | the function `plot_ensemble_spread` | not yet stated | `hpc/npe_plots.py`, `plot_ensemble_spread` | e5758302809f1d37 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEPLOTS-SAVEALLPLOTS-01 | the function `save_all_plots` | not yet stated | `hpc/npe_plots.py`, `save_all_plots` | 293b705b3f42ebdc | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_regions.py`, `<module>` | 905936eca2884715 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-RETAINEDMASS-01 | the function `retained_mass` | not yet stated | `hpc/npe_regions.py`, `retained_mass` | 5a71f44c5f5f4ed1 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-BOXATALPHA-01 | the function `_box_at_alpha` | not yet stated | `hpc/npe_regions.py`, `_box_at_alpha` | fc17a4e5b02eab01 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-RECORDINGBOX-01 | the class `RecordingBox` | not yet stated | `hpc/npe_regions.py`, `RecordingBox` | 6dc488baab8692af | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-CALIBRATEBOX-01 | the function `calibrate_box` | not yet stated | `hpc/npe_regions.py`, `calibrate_box` | 84380f0364758c0e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-EXTRACTRECORDINGREGION-01 | the function `extract_recording_region` | not yet stated | `hpc/npe_regions.py`, `extract_recording_region` | e0d01eb984e5fce6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-UNIONINTERVALS-01 | the function `union_intervals` | not yet stated | `hpc/npe_regions.py`, `union_intervals` | 9c806c6fa95ef044 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-AXISUNION-CLASS-01 | the class `AxisUnion`: its own statements | not yet stated | `hpc/npe_regions.py`, `AxisUnion.<class>` | 5ce316a8ba1a544e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-AXISUNION-SHRINKAGE-01 | the method `AxisUnion.shrinkage` | not yet stated | `hpc/npe_regions.py`, `AxisUnion.shrinkage` | 5b952bb47ced6840 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-AXISUNION-NSEGMENTS-01 | the method `AxisUnion.n_segments` | not yet stated | `hpc/npe_regions.py`, `AxisUnion.n_segments` | 9eb0e8c6a2699521 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-UNIONACROSSRECORDINGS-01 | the function `union_across_recordings` | not yet stated | `hpc/npe_regions.py`, `union_across_recordings` | 188dd69a385e915b | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-REQUIREPRECONDITIONS-01 | the function `require_preconditions` | not yet stated | `hpc/npe_regions.py`, `require_preconditions` | 7f0a9faff0ac3336 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-REGIONSET-CLASS-01 | the class `RegionSet`: its own statements | not yet stated | `hpc/npe_regions.py`, `RegionSet.<class>` | 352821b031795af1 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-REGIONSET-BOUNDSTHETA-01 | the method `RegionSet.bounds_theta` | not yet stated | `hpc/npe_regions.py`, `RegionSet.bounds_theta` | d4a8492375e17a93 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-REGIONSET-TOSIDECARDICT-01 | the method `RegionSet.to_sidecar_dict` | not yet stated | `hpc/npe_regions.py`, `RegionSet.to_sidecar_dict` | a117fdf8143a222d | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-BUILDREGIONSETS-01 | the function `build_region_sets` | not yet stated | `hpc/npe_regions.py`, `build_region_sets` | 74526bdbaa4bfad5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-BUILDANDWRITEALL-01 | the function `build_and_write_all` | not yet stated | `hpc/npe_regions.py`, `build_and_write_all` | a025bcfcdb66c188 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-REQUIREENSEMBLEDEPS-01 | the function `_require_ensemble_deps` | not yet stated | `hpc/npe_regions.py`, `_require_ensemble_deps` | 17441187718b5c8f | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPEREGIONS-EXTRACTREGIONSFROMREALDATA-01 | the function `extract_regions_from_real_data` | not yet stated | `hpc/npe_regions.py`, `extract_regions_from_real_data` | eea4193684c8ac07 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_tune.py`, `<module>` | b235e30d4a0f5d71 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-GITSHA-01 | the function `_git_sha` | not yet stated | `hpc/npe_tune.py`, `_git_sha` | 4e32a51ef2dad7ba | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-UTC-01 | the function `_utc` | not yet stated | `hpc/npe_tune.py`, `_utc` | edff5102629112d8 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-DEFAULTCONFIG-01 | the function `default_config` | not yet stated | `hpc/npe_tune.py`, `default_config` | 6404a837b0bcbf46 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-CAMPAIGNPATH-01 | the function `campaign_path` | not yet stated | `hpc/npe_tune.py`, `campaign_path` | 9392ae021aeb4e3e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-SAVECAMPAIGN-01 | the function `save_campaign` | not yet stated | `hpc/npe_tune.py`, `save_campaign` | b59a9b4490a224aa | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-LOADCAMPAIGN-01 | the function `load_campaign` | not yet stated | `hpc/npe_tune.py`, `load_campaign` | 785ecd50f859f42a | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-OPENBANKANDSPLIT-01 | the function `open_bank_and_split` | not yet stated | `hpc/npe_tune.py`, `open_bank_and_split` | 9c2bd390eac7d03e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-CMDFREEZESPLIT-01 | the function `cmd_freeze_split` | not yet stated | `hpc/npe_tune.py`, `cmd_freeze_split` | b986cf1566dde5cd | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-SAFEVERSIONS-01 | the function `_safe_versions` | not yet stated | `hpc/npe_tune.py`, `_safe_versions` | 8094ff7363d51703 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-RESOLVESPEC-01 | the function `_resolve_spec` | not yet stated | `hpc/npe_tune.py`, `_resolve_spec` | 6b2ecc5ab5be0d05 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-CMDEVALUATE-01 | the function `cmd_evaluate` | not yet stated | `hpc/npe_tune.py`, `cmd_evaluate` | b592f98ab1378e4f | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-CMDBASELINE-01 | the function `cmd_baseline` | not yet stated | `hpc/npe_tune.py`, `cmd_baseline` | d3259308c0a92d63 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-OBSERVATIONS-01 | the function `_observations` | not yet stated | `hpc/npe_tune.py`, `_observations` | cd8e9faf589c3fbb | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-CMDPROPOSE-01 | the function `cmd_propose` | not yet stated | `hpc/npe_tune.py`, `cmd_propose` | b67d5a6d0c90aa8f | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-SEEDSPREAD-01 | the function `_seed_spread` | not yet stated | `hpc/npe_tune.py`, `_seed_spread` | 7ad81d79bba7cb22 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-CMDSTATUS-01 | the function `cmd_status` | not yet stated | `hpc/npe_tune.py`, `cmd_status` | 6953ba7029c9c4f4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-CMDFINALISTS-01 | the function `cmd_finalists` | not yet stated | `hpc/npe_tune.py`, `cmd_finalists` | 401e7618e90b4e73 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-CMDLEARNINGCURVE-01 | the function `cmd_learning_curve` | not yet stated | `hpc/npe_tune.py`, `cmd_learning_curve` | 616a17138a94d4e5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-CMDREPORT-01 | the function `cmd_report` | not yet stated | `hpc/npe_tune.py`, `cmd_report` | adbb8235a4f3c272 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-BUILDPARSER-01 | the function `build_parser` | not yet stated | `hpc/npe_tune.py`, `build_parser` | 77cf2fcff38b56fa | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNE-MAIN-01 | the function `main` | not yet stated | `hpc/npe_tune.py`, `main` | 134e96653b0a07de | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_tune_benchmark.py`, `<module>` | 73849f0e01d220fd | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-BENCHMARKCONTRACT-CLASS-01 | the class `BenchmarkContract`: its own statements | not yet stated | `hpc/npe_tune_benchmark.py`, `BenchmarkContract.<class>` | d4c1cf93f8bd18b9 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-BENCHMARKCONTRACT-P-01 | the method `BenchmarkContract.p` | not yet stated | `hpc/npe_tune_benchmark.py`, `BenchmarkContract.p` | fe477c88f04457e3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-BENCHMARKCONTRACT-PRIOR-01 | the method `BenchmarkContract.prior` | not yet stated | `hpc/npe_tune_benchmark.py`, `BenchmarkContract.prior` | 18cf2e50049f4612 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-BENCHMARKCONTRACT-TODICT-01 | the method `BenchmarkContract.to_dict` | not yet stated | `hpc/npe_tune_benchmark.py`, `BenchmarkContract.to_dict` | ae786348d6f2de16 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-MAKEBENCHMARKCONTRACT-01 | the function `make_benchmark_contract` | not yet stated | `hpc/npe_tune_benchmark.py`, `make_benchmark_contract` | 1b60f6a871f6a7fa | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-BENCHMARKBANK-01 | the function `benchmark_bank` | not yet stated | `hpc/npe_tune_benchmark.py`, `benchmark_bank` | fbb75d1b446b961f | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-DEFAULTSHAPES-01 | the function `default_shapes` | not yet stated | `hpc/npe_tune_benchmark.py`, `default_shapes` | da6e8bc1eb4a759b | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-PRIORFLOORMC-CLASS-01 | the class `PriorFloorMC`: its own statements | not yet stated | `hpc/npe_tune_benchmark.py`, `PriorFloorMC.<class>` | afa26cdb9ecdcc92 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-PRIORFLOORMC-SUMMARY-01 | the method `PriorFloorMC.summary` | not yet stated | `hpc/npe_tune_benchmark.py`, `PriorFloorMC.summary` | ad65a4179088cc14 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-BENCHMARKPRIORFLOOR-01 | the function `benchmark_prior_floor` | not yet stated | `hpc/npe_tune_benchmark.py`, `benchmark_prior_floor` | f1adb36848d170af | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-SCOREAGAINSTMCFLOOR-01 | the function `score_against_mc_floor` | not yet stated | `hpc/npe_tune_benchmark.py`, `score_against_mc_floor` | 647c8ffa2976f40a | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-C2ST-01 | the function `c2st` | not yet stated | `hpc/npe_tune_benchmark.py`, `c2st` | 38ddb44763f899e6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-NPESAMPLESAT-01 | the function `npe_samples_at` | not yet stated | `hpc/npe_tune_benchmark.py`, `npe_samples_at` | b3de25c8f8674ce6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEBENCHMARK-MODERECOVERY-01 | the function `mode_recovery` | not yet stated | `hpc/npe_tune_benchmark.py`, `mode_recovery` | c03d1970bd0a5d11 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_tune_data.py`, `<module>` | ecba4d4765bb9d96 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-BANK-CLASS-01 | the class `Bank`: its own statements | not yet stated | `hpc/npe_tune_data.py`, `Bank.<class>` | d028a0a677e10cdb | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-BANK-N-01 | the method `Bank.n` | not yet stated | `hpc/npe_tune_data.py`, `Bank.n` | f77dc097895dd214 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-BANK-P-01 | the method `Bank.p` | not yet stated | `hpc/npe_tune_data.py`, `Bank.p` | 405cfd82055a153d | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-BANK-EMBEDDINGDIM-01 | the method `Bank.embedding_dim` | not yet stated | `hpc/npe_tune_data.py`, `Bank.embedding_dim` | b37c371c6f3015e6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-BANK-NGROUPS-01 | the method `Bank.n_groups` | not yet stated | `hpc/npe_tune_data.py`, `Bank.n_groups` | d9201b69e80252bb | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-DERIVEGROUPS-01 | the function `derive_groups` | not yet stated | `hpc/npe_tune_data.py`, `derive_groups` | ae150dddc2d52298 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-LOADBANK-01 | the function `load_bank` | not yet stated | `hpc/npe_tune_data.py`, `load_bank` | 264a07e1b0606706 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-SPLITMANIFEST-CLASS-01 | the class `SplitManifest`: its own statements | not yet stated | `hpc/npe_tune_data.py`, `SplitManifest.<class>` | 477dcc751fa71cef | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-SPLITMANIFEST-TODICT-01 | the method `SplitManifest.to_dict` | not yet stated | `hpc/npe_tune_data.py`, `SplitManifest.to_dict` | 7f31144a7b6e9f88 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-SPLITMANIFEST-HASHPAYLOAD-01 | the method `SplitManifest._hash_payload` | not yet stated | `hpc/npe_tune_data.py`, `SplitManifest._hash_payload` | fcb071d98dfb6712 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-SPLITMANIFEST-HASH-01 | the method `SplitManifest.hash` | not yet stated | `hpc/npe_tune_data.py`, `SplitManifest.hash` | 10001af24f373d6e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-SPLITMANIFEST-SIZES-01 | the method `SplitManifest.sizes` | not yet stated | `hpc/npe_tune_data.py`, `SplitManifest.sizes` | c182a240788ace71 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-SPLITMANIFEST-HASGATESPLIT-01 | the method `SplitManifest.has_gate_split` | not yet stated | `hpc/npe_tune_data.py`, `SplitManifest.has_gate_split` | f887b083e54bcf11 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-SPLITMANIFEST-SIDE-01 | the method `SplitManifest.side` | not yet stated | `hpc/npe_tune_data.py`, `SplitManifest.side` | 957996972695ee74 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-CONTRACTDIGEST-01 | the function `_contract_digest` | not yet stated | `hpc/npe_tune_data.py`, `_contract_digest` | 0b772f118c4761b5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-MAKESPLIT-01 | the function `make_split` | not yet stated | `hpc/npe_tune_data.py`, `make_split` | bc1a5e4ba28c5c7b | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-SAVESPLIT-01 | the function `save_split` | not yet stated | `hpc/npe_tune_data.py`, `save_split` | 12723f0c72a569ef | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-LOADSPLIT-01 | the function `load_split` | not yet stated | `hpc/npe_tune_data.py`, `load_split` | a52c8c35b8f4bbf5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-CHECKSPLIT-01 | the function `check_split` | not yet stated | `hpc/npe_tune_data.py`, `check_split` | d4e6bbe28cccd4cd | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-SUBSAMPLEGROUPS-01 | the function `subsample_groups` | not yet stated | `hpc/npe_tune_data.py`, `subsample_groups` | bf1939a3ba1e018f | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEDATA-SHAPEREPORT-01 | the function `shape_report` | not yet stated | `hpc/npe_tune_data.py`, `shape_report` | 2ad298f2c6e631c4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_tune_gates.py`, `<module>` | 92df99daaadf091a | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-GATERESULT-CLASS-01 | the class `GateResult`: its own statements | not yet stated | `hpc/npe_tune_gates.py`, `GateResult.<class>` | 85bf375b3e6eca45 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-GATERESULT-TODICT-01 | the method `GateResult.to_dict` | not yet stated | `hpc/npe_tune_gates.py`, `GateResult.to_dict` | ebd2b99c25559ada | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-GATERESULT-SUMMARY-01 | the method `GateResult.summary` | not yet stated | `hpc/npe_tune_gates.py`, `GateResult.summary` | 5c19211ad87b9cdf | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-GATEBATTERY-CLASS-01 | the class `GateBattery`: its own statements | not yet stated | `hpc/npe_tune_gates.py`, `GateBattery.<class>` | 65c4bb8a9eb77edf | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-GATEBATTERY-PASSED-01 | the method `GateBattery.passed` | not yet stated | `hpc/npe_tune_gates.py`, `GateBattery.passed` | 5b08ad9dbb944cd5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-GATEBATTERY-GET-01 | the method `GateBattery.get` | not yet stated | `hpc/npe_tune_gates.py`, `GateBattery.get` | f34ac5775920006b | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-GATEBATTERY-TODICT-01 | the method `GateBattery.to_dict` | not yet stated | `hpc/npe_tune_gates.py`, `GateBattery.to_dict` | ce082ac85a2ccd28 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-GATEBATTERY-SUMMARY-01 | the method `GateBattery.summary` | not yet stated | `hpc/npe_tune_gates.py`, `GateBattery.summary` | 77bf5ea996d5e373 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-DELTAMINFROMCONTROL-01 | the function `delta_min_from_control` | not yet stated | `hpc/npe_tune_gates.py`, `delta_min_from_control` | b715a9c3abad011e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-CONTROLVERDICT-CLASS-01 | the class `ControlVerdict`: its own statements | not yet stated | `hpc/npe_tune_gates.py`, `ControlVerdict.<class>` | cb05c9bca4d0eb70 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-CONTROLVERDICT-TODICT-01 | the method `ControlVerdict.to_dict` | not yet stated | `hpc/npe_tune_gates.py`, `ControlVerdict.to_dict` | ebd2b99c25559ada | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-CONTROLPVALUE-01 | the function `control_pvalue` | not yet stated | `hpc/npe_tune_gates.py`, `control_pvalue` | 06bc216ed7b05e9b | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-PERFINALISTCONTROLVERDICTS-01 | the function `per_finalist_control_verdicts` | not yet stated | `hpc/npe_tune_gates.py`, `per_finalist_control_verdicts` | 48578dee8d3a366f | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-FORMATCONTROLVERDICTS-01 | the function `format_control_verdicts` | not yet stated | `hpc/npe_tune_gates.py`, `format_control_verdicts` | e5ace0b7dc72e5a7 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-GATEG1INFORMATIVENESS-01 | the function `gate_g1_informativeness` | not yet stated | `hpc/npe_tune_gates.py`, `gate_g1_informativeness` | 02744209d9d1bd7f | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-GATEG2MARGINALCALIBRATION-01 | the function `gate_g2_marginal_calibration` | not yet stated | `hpc/npe_tune_gates.py`, `gate_g2_marginal_calibration` | f62f88ac7e440096 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-GATEG3JOINTCALIBRATION-01 | the function `gate_g3_joint_calibration` | not yet stated | `hpc/npe_tune_gates.py`, `gate_g3_joint_calibration` | 6246b7fd51f2a86f | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNEGATES-RUNALLGATES-01 | the function `run_all_gates` | not yet stated | `hpc/npe_tune_gates.py`, `run_all_gates` | 63b647f24b18fe6b | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNELEDGER-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_tune_ledger.py`, `<module>` | 35b813120cd39aa8 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNELEDGER-JSONSAFE-01 | the function `json_safe` | not yet stated | `hpc/npe_tune_ledger.py`, `json_safe` | 1cb352ef5c62b6e2 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNELEDGER-TRIALID-01 | the function `trial_id` | not yet stated | `hpc/npe_tune_ledger.py`, `trial_id` | 8ff89df36fcd33b6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNELEDGER-TRIALRECORD-CLASS-01 | the class `TrialRecord`: its own statements | not yet stated | `hpc/npe_tune_ledger.py`, `TrialRecord.<class>` | d480b5a038fac924 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNELEDGER-TRIALRECORD-TODICT-01 | the method `TrialRecord.to_dict` | not yet stated | `hpc/npe_tune_ledger.py`, `TrialRecord.to_dict` | 829011aed10213f0 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNELEDGER-ENSUREDIR-01 | the function `_ensure_dir` | not yet stated | `hpc/npe_tune_ledger.py`, `_ensure_dir` | 517f2ff07ed85157 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNELEDGER-WRITETRIAL-01 | the function `write_trial` | not yet stated | `hpc/npe_tune_ledger.py`, `write_trial` | 17a5af23afe307ea | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNELEDGER-READTRIAL-01 | the function `read_trial` | not yet stated | `hpc/npe_tune_ledger.py`, `read_trial` | 7bd16dd78e5a816d | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNELEDGER-LOADLEDGER-01 | the function `load_ledger` | not yet stated | `hpc/npe_tune_ledger.py`, `load_ledger` | 25eebc11dca1c57c | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNELEDGER-LEDGERTABLE-01 | the function `ledger_table` | not yet stated | `hpc/npe_tune_ledger.py`, `ledger_table` | e2473b8723397150 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNELEDGER-WRITEPENDING-01 | the function `write_pending` | not yet stated | `hpc/npe_tune_ledger.py`, `write_pending` | 975ac1ce211b8943 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNELEDGER-PENDINGIDS-01 | the function `pending_ids` | not yet stated | `hpc/npe_tune_ledger.py`, `pending_ids` | 099207d3720e6c84 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNELEDGER-CLEARPENDING-01 | the function `clear_pending` | not yet stated | `hpc/npe_tune_ledger.py`, `clear_pending` | a281abe70b7391dc | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESCORE-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_tune_score.py`, `<module>` | 949f7619cd3cb688 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESCORE-PRIORFLOOR-01 | the function `prior_floor` | not yet stated | `hpc/npe_tune_score.py`, `prior_floor` | 6e6191340a3d8485 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESCORE-HELDOUTNLL-01 | the function `heldout_nll` | not yet stated | `hpc/npe_tune_score.py`, `heldout_nll` | de534addf3e7b429 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESCORE-INFORMATIONGAIN-01 | the function `information_gain` | not yet stated | `hpc/npe_tune_score.py`, `information_gain` | e202473e72304dcf | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESCORE-BOOTSTRAPCI-01 | the function `bootstrap_ci` | not yet stated | `hpc/npe_tune_score.py`, `bootstrap_ci` | bcaf737b60db0413 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESCORE-SCORERESULT-CLASS-01 | the class `ScoreResult`: its own statements | not yet stated | `hpc/npe_tune_score.py`, `ScoreResult.<class>` | b345290266845f8d | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESCORE-SCORERESULT-TODICT-01 | the method `ScoreResult.to_dict` | not yet stated | `hpc/npe_tune_score.py`, `ScoreResult.to_dict` | 11f5b3f3360de395 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESCORE-SCORERESULT-SUMMARY-01 | the method `ScoreResult.summary` | not yet stated | `hpc/npe_tune_score.py`, `ScoreResult.summary` | 188aed946b4ab29b | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESCORE-MIXTURELOGPROB-01 | the function `mixture_log_prob` | not yet stated | `hpc/npe_tune_score.py`, `mixture_log_prob` | f8377e32af638b13 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESCORE-CHECKJENSEN-01 | the function `check_jensen` | not yet stated | `hpc/npe_tune_score.py`, `check_jensen` | af3885433be2870c | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESCORE-SCOREFROMLOGPROBS-01 | the function `score_from_log_probs` | not yet stated | `hpc/npe_tune_score.py`, `score_from_log_probs` | 2c7ea642cd8215f5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_tune_search.py`, `<module>` | 591b58125b3451ae | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-SPACEADAPTER-01 | the class `SpaceAdapter` | not yet stated | `hpc/npe_tune_search.py`, `SpaceAdapter` | 634642dd230b1367 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-SPACESPEC-CLASS-01 | the class `SpaceSpec`: its own statements | not yet stated | `hpc/npe_tune_search.py`, `SpaceSpec.<class>` | 7f294bee969b7195 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-SPACESPEC-TODICT-01 | the method `SpaceSpec.to_dict` | not yet stated | `hpc/npe_tune_search.py`, `SpaceSpec.to_dict` | 6c1e5bfea4ea713d | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-DEFAULTSPACE-01 | the function `default_space` | not yet stated | `hpc/npe_tune_search.py`, `default_space` | cf926d534839a88a | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-SPACEDIMENSIONS-01 | the function `space_dimensions` | not yet stated | `hpc/npe_tune_search.py`, `space_dimensions` | ba17ac94671eaab0 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-CONFIGFROMPOINT-01 | the function `config_from_point` | not yet stated | `hpc/npe_tune_search.py`, `config_from_point` | 4e8ed0573a7b14d9 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-POINTFROMCONFIG-01 | the function `point_from_config` | not yet stated | `hpc/npe_tune_search.py`, `point_from_config` | 1588c0c8a7945b09 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-BUILDOPTIMIZER-01 | the function `build_optimizer` | not yet stated | `hpc/npe_tune_search.py`, `build_optimizer` | 88b9ee74c519aeda | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-PROPOSE-01 | the function `propose` | not yet stated | `hpc/npe_tune_search.py`, `propose` | d14ce6856358fd95 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-CONFIGKEY-01 | the function `_config_key` | not yet stated | `hpc/npe_tune_search.py`, `_config_key` | bfcd7ed59e773dbf | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-NPEBOUNDARYAXES-01 | the function `_npe_boundary_axes` | not yet stated | `hpc/npe_tune_search.py`, `_npe_boundary_axes` | 44b0353ab540ec29 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-CONVERGENCETRACE-01 | the function `convergence_trace` | not yet stated | `hpc/npe_tune_search.py`, `convergence_trace` | 0f71e7d3568cd2b1 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-ESCALATIONVERDICT-CLASS-01 | the class `EscalationVerdict`: its own statements | not yet stated | `hpc/npe_tune_search.py`, `EscalationVerdict.<class>` | 40ac56400d30b6a5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-ESCALATIONVERDICT-SUMMARY-01 | the method `EscalationVerdict.summary` | not yet stated | `hpc/npe_tune_search.py`, `EscalationVerdict.summary` | e710e621c2bea9db | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNESEARCH-ESCALATIONVERDICT-01 | the function `escalation_verdict` | not yet stated | `hpc/npe_tune_search.py`, `escalation_verdict` | 6058c4c9c818886b | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNETRAIN-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/npe_tune_train.py`, `<module>` | f4d7a14f41721bb2 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNETRAIN-MEMBERRECORD-CLASS-01 | the class `MemberRecord`: its own statements | not yet stated | `hpc/npe_tune_train.py`, `MemberRecord.<class>` | 0e0542611d6c3482 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNETRAIN-MEMBERRECORD-TODICT-01 | the method `MemberRecord.to_dict` | not yet stated | `hpc/npe_tune_train.py`, `MemberRecord.to_dict` | 28bd5256f5733fb8 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNETRAIN-MAKECONFIG-01 | the function `make_config` | not yet stated | `hpc/npe_tune_train.py`, `make_config` | fcede99b28bf3169 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNETRAIN-LIBRARYVERSIONS-01 | the function `library_versions` | not yet stated | `hpc/npe_tune_train.py`, `library_versions` | 206260a18718875c | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNETRAIN-EXTRACTSUMMARY-01 | the function `_extract_summary` | not yet stated | `hpc/npe_tune_train.py`, `_extract_summary` | 280c687456c85e8e | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNETRAIN-TRAINSINGLEWITHSUMMARY-01 | the function `_train_single_with_summary` | not yet stated | `hpc/npe_tune_train.py`, `_train_single_with_summary` | 87ab227a67565662 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNETRAIN-TRAINMEMBERS-01 | the function `train_members` | not yet stated | `hpc/npe_tune_train.py`, `train_members` | a7bce9f51473ab24 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNETRAIN-SAVEMEMBERS-01 | the function `save_members` | not yet stated | `hpc/npe_tune_train.py`, `save_members` | 1f5b88098d4bddac | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNETRAIN-LOADMEMBERS-01 | the function `load_members` | not yet stated | `hpc/npe_tune_train.py`, `load_members` | ac5962e610232861 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNETRAIN-BUILDENSEMBLE-01 | the function `build_ensemble` | not yet stated | `hpc/npe_tune_train.py`, `build_ensemble` | 980f3cf6457259f4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNETRAIN-EXTENDENSEMBLE-01 | the function `extend_ensemble` | not yet stated | `hpc/npe_tune_train.py`, `extend_ensemble` | 821c57a043aacbab | 2027-01-02, 5b3d3418 | C2 |
| HPC-NPETUNETRAIN-EVALUATELOGPROBS-01 | the function `evaluate_log_probs` | not yet stated | `hpc/npe_tune_train.py`, `evaluate_log_probs` | 4c5443c330163421 | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORRESTRICTION-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/prior_restriction.py`, `<module>` | 2f669d78ffb0ae0a | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORRESTRICTION-LOADTHETA-01 | the function `load_theta` | not yet stated | `hpc/prior_restriction.py`, `load_theta` | dd54be4b6d507d75 | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORRESTRICTION-MAIN-01 | the function `main` | not yet stated | `hpc/prior_restriction.py`, `main` | e295cc7adc77cbc9 | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORTRUNCATE-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/prior_truncate.py`, `<module>` | 04222ad6f3ff129a | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORTRUNCATE-PARSEARGS-01 | the function `parse_args` | not yet stated | `hpc/prior_truncate.py`, `parse_args` | 61ed00e92eb3768f | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORTRUNCATE-LOADARMS-01 | the function `load_arms` | not yet stated | `hpc/prior_truncate.py`, `load_arms` | abfd0b6d1a21e750 | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORTRUNCATE-GETENSEMBLE-01 | the function `get_ensemble` | not yet stated | `hpc/prior_truncate.py`, `get_ensemble` | 1f9d385afcb216f1 | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORTRUNCATE-WINDOWEXTENTS-01 | the function `window_extents` | not yet stated | `hpc/prior_truncate.py`, `window_extents` | 4c33c1e1bec0cea9 | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORTRUNCATE-ENVELOPE-01 | the function `_envelope` | not yet stated | `hpc/prior_truncate.py`, `_envelope` | 057e80bec61c984f | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORTRUNCATE-POOLEDQUANTILES-01 | the function `_pooled_quantiles` | not yet stated | `hpc/prior_truncate.py`, `_pooled_quantiles` | 188726a97e296753 | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORTRUNCATE-PADCLIP-01 | the function `_pad_clip` | not yet stated | `hpc/prior_truncate.py`, `_pad_clip` | e78757bac5bd2b17 | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORTRUNCATE-MASSFRACTION-01 | the function `_mass_fraction` | not yet stated | `hpc/prior_truncate.py`, `_mass_fraction` | 6eb1edeb75d2d76f | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORTRUNCATE-BOXDICT-01 | the function `_box_dict` | not yet stated | `hpc/prior_truncate.py`, `_box_dict` | fe675add55e3fe43 | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORTRUNCATE-BUILDBOXES-01 | the function `build_boxes` | not yet stated | `hpc/prior_truncate.py`, `build_boxes` | 241c1de2e8ce6b13 | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORTRUNCATE-PRINTSUMMARY-01 | the function `print_summary` | not yet stated | `hpc/prior_truncate.py`, `print_summary` | 0bf8cedbc69b3c4d | 2027-01-02, 5b3d3418 | C2 |
| HPC-PRIORTRUNCATE-MAIN-01 | the function `main` | not yet stated | `hpc/prior_truncate.py`, `main` | 6397d56d48e56495 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RECOVERNPZ-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/recover_npz.py`, `<module>` | b6b19661cd00a394 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RECOVERNPZ-MAIN-01 | the function `main` | not yet stated | `hpc/recover_npz.py`, `main` | ce072922c205a875 | 2027-01-02, 5b3d3418 | C2 |
| HPC-REPLOT-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/replot.py`, `<module>` | a10fc4fb3ed0effd | 2027-01-02, 5b3d3418 | C2 |
| HPC-REPLOT-GET-01 | the function `_get` | not yet stated | `hpc/replot.py`, `_get` | a15871024be1f134 | 2027-01-02, 5b3d3418 | C2 |
| HPC-REPLOT-MAIN-01 | the function `main` | not yet stated | `hpc/replot.py`, `main` | 8d015c9aa127b2b3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICBENCHMARK-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/run_synthetic_benchmark.py`, `<module>` | e4387462984632a4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICBENCHMARK-OBSERVATION-01 | the function `_observation` | not yet stated | `hpc/run_synthetic_benchmark.py`, `_observation` | 458f4c4ecf7628d5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICBENCHMARK-MIDPOINTCONFIG-01 | the function `_midpoint_config` | not yet stated | `hpc/run_synthetic_benchmark.py`, `_midpoint_config` | a2030dfa1174f468 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICBENCHMARK-LOG-01 | the function `_log` | not yet stated | `hpc/run_synthetic_benchmark.py`, `_log` | 3468a651b4f02be6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICBENCHMARK-BANNER-01 | the function `_banner` | not yet stated | `hpc/run_synthetic_benchmark.py`, `_banner` | 4f5ffdd92e643eb1 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICBENCHMARK-ASSERTION-CLASS-01 | the class `Assertion`: its own statements | not yet stated | `hpc/run_synthetic_benchmark.py`, `Assertion.<class>` | 439985f2f1a8c36d | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICBENCHMARK-ASSERTION-INIT-01 | the method `Assertion.__init__` | not yet stated | `hpc/run_synthetic_benchmark.py`, `Assertion.__init__` | 877e4245972fa80e | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICBENCHMARK-ASSERTION-CHECK-01 | the method `Assertion.check` | not yet stated | `hpc/run_synthetic_benchmark.py`, `Assertion.check` | d3e0ed1e9c818f47 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICBENCHMARK-RUNONESHAPE-01 | the function `run_one_shape` | not yet stated | `hpc/run_synthetic_benchmark.py`, `run_one_shape` | 50be120fc727c877 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICBENCHMARK-BUILDPARSER-01 | the function `build_parser` | not yet stated | `hpc/run_synthetic_benchmark.py`, `build_parser` | 0429544816f674b1 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICBENCHMARK-MAIN-01 | the function `main` | not yet stated | `hpc/run_synthetic_benchmark.py`, `main` | 025049a192ab38a8 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICTRIAL-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/run_synthetic_trial.py`, `<module>` | 3f19cee261f08c8d | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICTRIAL-TIMER-CLASS-01 | the class `Timer`: its own statements | not yet stated | `hpc/run_synthetic_trial.py`, `Timer.<class>` | 9a3e5b13e7e97591 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICTRIAL-TIMER-INIT-01 | the method `Timer.__init__` | not yet stated | `hpc/run_synthetic_trial.py`, `Timer.__init__` | 5d5d320d6a8da979 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICTRIAL-TIMER-START-01 | the method `Timer.start` | not yet stated | `hpc/run_synthetic_trial.py`, `Timer.start` | 5ea08a3f6f5ef8d9 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICTRIAL-TIMER-STOP-01 | the method `Timer.stop` | not yet stated | `hpc/run_synthetic_trial.py`, `Timer.stop` | 60744cf8f9d9abc0 | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICTRIAL-TIMER-TABLE-01 | the method `Timer.table` | not yet stated | `hpc/run_synthetic_trial.py`, `Timer.table` | 1153f97092514a2f | 2027-01-02, 5b3d3418 | C2 |
| HPC-RUNSYNTHETICTRIAL-MAIN-01 | the function `main` | not yet stated | `hpc/run_synthetic_trial.py`, `main` | 9dfc1b884de8f985 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `<module>` | 9ffb4f025b1b1208 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `check` | 5321812d882146b6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-RUN-01 | the function `run` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `run` | 19d006d6d8419714 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-RANDOMEFFECTS-01 | the function `random_effects` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `random_effects` | 2e74432a58d3f17d | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-FISHERICCSD-01 | the function `fisher_icc_sd` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `fisher_icc_sd` | 1dfc84304b5e9197 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-B1ICCRECOVERY-01 | the function `b1_icc_recovery` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `b1_icc_recovery` | 3f466c0cf7e1d753 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-B2SEMATCHESANALYTICSD-01 | the function `b2_se_matches_analytic_sd` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `b2_se_matches_analytic_sd` | 24e561a8586d3ba6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-B3ERRORLAW-01 | the function `b3_error_law` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `b3_error_law` | 7ffce6470cacd875 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-B4MEANDOMINATESONE-01 | the function `b4_mean_dominates_one` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `b4_mean_dominates_one` | ee1d64a9218e66f7 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-B5ALLVSMEAN-01 | the function `b5_all_vs_mean` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `b5_all_vs_mean` | 76dbe7cc10fe05e6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-B6CONSTANTD-01 | the function `b6_constant_d` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `b6_constant_d` | e08afeda145c7e89 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-B7GUARDS-01 | the function `b7_guards` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `b7_guards` | 2a812d9548b312eb | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-B8DETERMINISM-01 | the function `b8_determinism` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `b8_determinism` | 2f6a147758c26e68 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-B9TAIL-01 | the function `b9_tail` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `b9_tail` | 7a00b15e659a448c | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-B10CALLERACCESSPATTERNS-01 | the function `b10_caller_access_patterns` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `b10_caller_access_patterns` | 08ffa4f845324910 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-B11UNBALANCED-01 | the function `b11_unbalanced` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `b11_unbalanced` | cd0c393adf978e81 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-B12CLI-01 | the function `b12_cli` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `b12_cli` | 76e865d6169b4b26 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-B13COVERAGE-01 | the function `b13_coverage` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `b13_coverage` | 983a29591e1c5054 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTBOOTSTRAPPAIRED-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_test_bootstrap_paired.py`, `main` | 13dddfb7bf110a98 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTDIAGNOSTICS-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_test_diagnostics.py`, `<module>` | 28fa728511f7410a | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTDIAGNOSTICS-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_test_diagnostics.py`, `check` | 5321812d882146b6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTDIAGNOSTICS-RUN-01 | the function `run` | not yet stated | `hpc/smoke_test_diagnostics.py`, `run` | f62f29424a9a4ae5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTDIAGNOSTICS-CALIBRATIONSET-01 | the function `calibration_set` | not yet stated | `hpc/smoke_test_diagnostics.py`, `calibration_set` | e17a15f25ea1e4ea | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTDIAGNOSTICS-PRIORSAMPLESASPOSTERIOR-01 | the function `prior_samples_as_posterior` | not yet stated | `hpc/smoke_test_diagnostics.py`, `prior_samples_as_posterior` | ae8f5fff1afaff73 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTDIAGNOSTICS-D1MMDBOTHDIRECTIONS-01 | the function `d1_mmd_both_directions` | not yet stated | `hpc/smoke_test_diagnostics.py`, `d1_mmd_both_directions` | dd8b5a201816a203 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTDIAGNOSTICS-D2GEODESICNN-01 | the function `d2_geodesic_nn` | not yet stated | `hpc/smoke_test_diagnostics.py`, `d2_geodesic_nn` | bb207ca1b0ad84c3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTDIAGNOSTICS-D3SBCPASSESONEXACT-01 | the function `d3_sbc_passes_on_exact` | not yet stated | `hpc/smoke_test_diagnostics.py`, `d3_sbc_passes_on_exact` | cc2e1e6771a56dc4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTDIAGNOSTICS-D4SBCNAMESTHEFAILURE-01 | the function `d4_sbc_names_the_failure` | not yet stated | `hpc/smoke_test_diagnostics.py`, `d4_sbc_names_the_failure` | 1ee3cb38a85b30e0 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTDIAGNOSTICS-D5BLINDSPOT-01 | the function `d5_blind_spot` | not yet stated | `hpc/smoke_test_diagnostics.py`, `d5_blind_spot` | 8b596ab03e5744b3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTDIAGNOSTICS-D6TARP-01 | the function `d6_tarp` | not yet stated | `hpc/smoke_test_diagnostics.py`, `d6_tarp` | 1d7c4b04456a2e33 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTDIAGNOSTICS-D7CONTRACTION-01 | the function `d7_contraction` | not yet stated | `hpc/smoke_test_diagnostics.py`, `d7_contraction` | 5975f2de35d0fa8b | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTDIAGNOSTICS-D8INFORMATIONSPECTRUM-01 | the function `d8_information_spectrum` | not yet stated | `hpc/smoke_test_diagnostics.py`, `d8_information_spectrum` | 3118f87970018a74 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTDIAGNOSTICS-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_test_diagnostics.py`, `main` | fb40f08a5a81f4f5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTG3TARPSUBSTITUTION-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_test_g3_tarp_substitution.py`, `<module>` | b2cf0c9f1298605d | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTG3TARPSUBSTITUTION-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_test_g3_tarp_substitution.py`, `check` | c225a2f794b84176 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTG3TARPSUBSTITUTION-CALIBRATED-01 | the function `calibrated` | not yet stated | `hpc/smoke_test_g3_tarp_substitution.py`, `calibrated` | 611629d8f9c3f21e | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTG3TARPSUBSTITUTION-PRIORPOSTERIOR-01 | the function `prior_posterior` | not yet stated | `hpc/smoke_test_g3_tarp_substitution.py`, `prior_posterior` | 43ff6d63b0d77f87 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTG3TARPSUBSTITUTION-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_test_g3_tarp_substitution.py`, `main` | 62edf24d4a9b4bd4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGATE-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_test_gate.py`, `<module>` | ddc4907544b3e76e | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGATE-SETDIMS-01 | the function `set_dims` | not yet stated | `hpc/smoke_test_gate.py`, `set_dims` | 1f7a7aa83fe4aa39 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGATE-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_test_gate.py`, `check` | 38c4fbd85330a4bf | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGATE-SIDECAR-01 | the function `_sidecar` | not yet stated | `hpc/smoke_test_gate.py`, `_sidecar` | 211e269373f72261 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGATE-WRITESHARD-01 | the function `_write_shard` | not yet stated | `hpc/smoke_test_gate.py`, `_write_shard` | e4057d86f65fe692 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGATE-BUILDFIXTURE-01 | the function `build_fixture` | not yet stated | `hpc/smoke_test_gate.py`, `build_fixture` | db7b36615a121374 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGATE-RUNALLDIMS-01 | the function `run_all_dims` | not yet stated | `hpc/smoke_test_gate.py`, `run_all_dims` | 7a73940ceb3722ce | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGATE-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_test_gate.py`, `main` | 327ae922b177c4c9 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_test_gmm.py`, `<module>` | 40faae1d0f0f5490 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_test_gmm.py`, `check` | 5321812d882146b6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-RUN-01 | the function `run` | not yet stated | `hpc/smoke_test_gmm.py`, `run` | 19d006d6d8419714 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-BENCH-01 | the function `_bench` | not yet stated | `hpc/smoke_test_gmm.py`, `_bench` | 22d01d92475c061a | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-OBSERVATION-01 | the function `_observation` | not yet stated | `hpc/smoke_test_gmm.py`, `_observation` | 28d638ae20f07ded | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-G1ANALYTICPOSTERIORISCORRECT-01 | the function `g1_analytic_posterior_is_correct` | not yet stated | `hpc/smoke_test_gmm.py`, `g1_analytic_posterior_is_correct` | 07de97f85cc127e2 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-G2NULLSPACEPROPERTIES-01 | the function `g2_nullspace_properties` | not yet stated | `hpc/smoke_test_gmm.py`, `g2_nullspace_properties` | e989ea55b0675868 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-G3PROBLEMISDISCRIMINATING-01 | the function `g3_problem_is_discriminating` | not yet stated | `hpc/smoke_test_gmm.py`, `g3_problem_is_discriminating` | f5ae443f9a6eac98 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-TRAIN-01 | the function `_train` | not yet stated | `hpc/smoke_test_gmm.py`, `_train` | a7cffc96f1c8fa9f | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-C2ST-01 | the function `_c2st` | not yet stated | `hpc/smoke_test_gmm.py`, `_c2st` | d06d48c8688dd69c | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-NPESAMPLES-01 | the function `_npe_samples` | not yet stated | `hpc/smoke_test_gmm.py`, `_npe_samples` | 8a8f1988fd94ba47 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-G4C2STRECOVERY-01 | the function `g4_c2st_recovery` | not yet stated | `hpc/smoke_test_gmm.py`, `g4_c2st_recovery` | d5269315b9d0f598 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-G5MODERECOVERY-01 | the function `g5_mode_recovery` | not yet stated | `hpc/smoke_test_gmm.py`, `g5_mode_recovery` | 582157996ec295b8 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-G6NEGATIVECONTROL-01 | the function `g6_negative_control` | not yet stated | `hpc/smoke_test_gmm.py`, `g6_negative_control` | a2575d83db12ed41 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-DEMO-01 | the function `demo` | not yet stated | `hpc/smoke_test_gmm.py`, `demo` | 9e669a2671e4210e | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMM-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_test_gmm.py`, `main` | d0bc1a191c6f3757 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `<module>` | 907e583e6bba2837 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `check` | 1973a5020334927d | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-BENCH-01 | the function `bench` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `bench` | 720dc1c9013d4a11 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-ROTATIONS-01 | the function `rotations` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `rotations` | 5034309d08155244 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-NULLPROJECTOR-01 | the function `null_projector` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `null_projector` | 2ba5f126ba2f5496 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-ROTATEDSVD-CLASS-01 | the class `rotated_svd`: its own statements | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `rotated_svd.<class>` | 492a92b29ab992a4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-ROTATEDSVD-INIT-01 | the method `rotated_svd.__init__` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `rotated_svd.__init__` | b02dbc56f8872dc1 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-ROTATEDSVD-ENTER-01 | the method `rotated_svd.__enter__` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `rotated_svd.__enter__` | 2a305f5a872860b6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-ROTATEDSVD-EXIT-01 | the method `rotated_svd.__exit__` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `rotated_svd.__exit__` | 3d42953fc69dbd7c | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-CALIBRATION-01 | the function `calibration` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `calibration` | bbda664ce92dfe76 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-B1-01 | the function `b1` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `b1` | a79e383ea784946d | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-B2-01 | the function `b2` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `b2` | fec31b0ef1c11a5a | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-B3-01 | the function `b3` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `b3` | 235d63308975ac69 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-B4-01 | the function `b4` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `b4` | 94bc7eec04123fa3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-B5-01 | the function `b5` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `b5` | 1f8b8e316ef6a5ea | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-B6-01 | the function `b6` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `b6` | b212ad34f996dff7 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-B7-01 | the function `b7` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `b7` | be8e2a97d9685443 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTGMMBASISINVARIANCE-B8-01 | the function `b8` | not yet stated | `hpc/smoke_test_gmm_basis_invariance.py`, `b8` | 894e1b560b603c46 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_test_local.py`, `<module>` | 236f5e78c39acd45 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_test_local.py`, `check` | 5321812d882146b6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-SKIP-01 | the class `Skip` | not yet stated | `hpc/smoke_test_local.py`, `Skip` | b0b03351de223c3d | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-RUN-01 | the function `run` | not yet stated | `hpc/smoke_test_local.py`, `run` | efb236f3373724c1 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-HAVESBI-01 | the function `have_sbi` | not yet stated | `hpc/smoke_test_local.py`, `have_sbi` | 9f7215c724eecb80 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-NARROWPOSTERIOR-01 | the function `narrow_posterior` | not yet stated | `hpc/smoke_test_local.py`, `narrow_posterior` | 11d39da6f738c03d | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-CALIB-CLASS-01 | the class `Calib`: its own statements | not yet stated | `hpc/smoke_test_local.py`, `Calib.<class>` | d426bae23156c7fd | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-CALIB-HPD-01 | the method `Calib.hpd` | not yet stated | `hpc/smoke_test_local.py`, `Calib.hpd` | 68744ca13fc1808b | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-CALIB-CORE-01 | the method `Calib.core` | not yet stated | `hpc/smoke_test_local.py`, `Calib.core` | a942821786809768 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-CALIB-FAR-01 | the method `Calib.far` | not yet stated | `hpc/smoke_test_local.py`, `Calib.far` | f2bd11d379f793eb | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-CALIBRATIONSET-01 | the function `calibration_set` | not yet stated | `hpc/smoke_test_local.py`, `calibration_set` | a2ba03849cca38a2 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-PICK-01 | the function `pick` | not yet stated | `hpc/smoke_test_local.py`, `pick` | 82c51a22a59f82bc | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-L0PLUMBING-01 | the function `l0_plumbing` | not yet stated | `hpc/smoke_test_local.py`, `l0_plumbing` | 4e3221315573bf44 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-LCTGLOBAL-01 | the function `_lct_global` | not yet stated | `hpc/smoke_test_local.py`, `_lct_global` | 0a272cb9eb4f30c7 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-L1LCTEXACT-01 | the function `l1_lct_exact` | not yet stated | `hpc/smoke_test_local.py`, `l1_lct_exact` | 7a30cc595c068121 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-L2LCTGLOBALFAILURE-01 | the function `l2_lct_global_failure` | not yet stated | `hpc/smoke_test_local.py`, `l2_lct_global_failure` | 5ccb4313bed7c21d | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-L3ONESEED-01 | the function `_l3_one_seed` | not yet stated | `hpc/smoke_test_local.py`, `_l3_one_seed` | f74de22f228cee2a | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-L3LOCALFAILUREGLOBALBLIND-01 | the function `l3_local_failure_global_blind` | not yet stated | `hpc/smoke_test_local.py`, `l3_local_failure_global_blind` | ee6f5a98b9513173 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-PVALUESOVERSEEDS-01 | the function `_pvalues_over_seeds` | not yet stated | `hpc/smoke_test_local.py`, `_pvalues_over_seeds` | 13d4b00042ece0f6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-MAKEL4-01 | the function `make_l4` | not yet stated | `hpc/smoke_test_local.py`, `make_l4` | ae6b9e9d16bb3ea5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-MAKEL5-01 | the function `make_l5` | not yet stated | `hpc/smoke_test_local.py`, `make_l5` | 8f8e4cea0b00a71b | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-LC2STARGS-01 | the function `_lc2st_args` | not yet stated | `hpc/smoke_test_local.py`, `_lc2st_args` | 25dbb36d94bc419c | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-L6LC2STGROSSFAILURE-01 | the function `l6_lc2st_gross_failure` | not yet stated | `hpc/smoke_test_local.py`, `l6_lc2st_gross_failure` | ccedd0fe6db2cdc0 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-L7CACHEDNULLISVALID-01 | the function `l7_cached_null_is_valid` | not yet stated | `hpc/smoke_test_local.py`, `l7_cached_null_is_valid` | 8a86a4a7783aeeaf | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-L8LC2STLOCALFAILURE-01 | the function `l8_lc2st_local_failure` | not yet stated | `hpc/smoke_test_local.py`, `l8_lc2st_local_failure` | bc9493c607e5b7df | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTLOCAL-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_test_local.py`, `main` | 2e2eff482e49d9b6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_test_misspec.py`, `<module>` | 9d54cadcece5a0c2 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_test_misspec.py`, `check` | 5321812d882146b6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-RUN-01 | the function `run` | not yet stated | `hpc/smoke_test_misspec.py`, `run` | 80335b52ca6f36ae | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-SPHERE-01 | the function `sphere` | not yet stated | `hpc/smoke_test_misspec.py`, `sphere` | d831ff5a12d0863a | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-BASECENTRE-01 | the function `base_centre` | not yet stated | `hpc/smoke_test_misspec.py`, `base_centre` | 78d44c29ef6edaab | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-CLUSTEREDREAL-01 | the function `clustered_real` | not yet stated | `hpc/smoke_test_misspec.py`, `clustered_real` | e72bc5ef5b930ad4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-SIMCLOUD-01 | the function `sim_cloud` | not yet stated | `hpc/smoke_test_misspec.py`, `sim_cloud` | 247f2a579e20c312 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-G0PLUMBING-01 | the function `g0_plumbing` | not yet stated | `hpc/smoke_test_misspec.py`, `g0_plumbing` | 729688757e7114b0 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-GATEIID-01 | the function `_gate_iid` | not yet stated | `hpc/smoke_test_misspec.py`, `_gate_iid` | 305a13ab54e73444 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-G1QUIETWHENWELLSPECIFIED-01 | the function `g1_quiet_when_well_specified` | not yet stated | `hpc/smoke_test_misspec.py`, `g1_quiet_when_well_specified` | f00be56b67edcc7d | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-G2FIRESWHENMISSPECIFIED-01 | the function `g2_fires_when_misspecified` | not yet stated | `hpc/smoke_test_misspec.py`, `g2_fires_when_misspecified` | b7a6566ca89c76e1 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-G3ONESEED-01 | the function `_g3_one_seed` | not yet stated | `hpc/smoke_test_misspec.py`, `_g3_one_seed` | b961ffaeccac73b7 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-G3CLUSTEREDNULL-01 | the function `g3_clustered_null` | not yet stated | `hpc/smoke_test_misspec.py`, `g3_clustered_null` | 409ad4e05a3de342 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-MAKEG4-01 | the function `make_g4` | not yet stated | `hpc/smoke_test_misspec.py`, `make_g4` | 4633d1862f0c9081 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-G5PERRECORDINGLOCALISATION-01 | the function `g5_per_recording_localisation` | not yet stated | `hpc/smoke_test_misspec.py`, `g5_per_recording_localisation` | 5643a97fed3e8783 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-G6PERCLASS-01 | the function `g6_per_class` | not yet stated | `hpc/smoke_test_misspec.py`, `g6_per_class` | 04061a5252aabd69 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-G7MINIMUMDETECTABLESHIFT-01 | the function `g7_minimum_detectable_shift` | not yet stated | `hpc/smoke_test_misspec.py`, `g7_minimum_detectable_shift` | 2fc55ce9fb1907db | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTMISSPEC-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_test_misspec.py`, `main` | 4a756b8a3f603ea0 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_test_npe.py`, `<module>` | 21f3924e6546a1f5 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_test_npe.py`, `check` | 5321812d882146b6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-RUN-01 | the function `run` | not yet stated | `hpc/smoke_test_npe.py`, `run` | 310e6ac0ce679df9 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-T1COORDINATEALGEBRA-01 | the function `t1_coordinate_algebra` | not yet stated | `hpc/smoke_test_npe.py`, `t1_coordinate_algebra` | 80088d7a549fe299 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-T2CONTRACTASSERTIONS-01 | the function `t2_contract_assertions` | not yet stated | `hpc/smoke_test_npe.py`, `t2_contract_assertions` | 8f134daa10bb980a | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-T3ARRAYVALIDATION-01 | the function `t3_array_validation` | not yet stated | `hpc/smoke_test_npe.py`, `t3_array_validation` | 0bb4602ff6220210 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-T4SHARDROUNDTRIP-01 | the function `t4_shard_roundtrip` | not yet stated | `hpc/smoke_test_npe.py`, `t4_shard_roundtrip` | 46d78fd06d1fc165 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-T5CROSSSHARD-01 | the function `t5_cross_shard` | not yet stated | `hpc/smoke_test_npe.py`, `t5_cross_shard` | 8a0c336d53e13a17 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-LINGAUSSPROBLEM-01 | the function `_lingauss_problem` | not yet stated | `hpc/smoke_test_npe.py`, `_lingauss_problem` | 09d37a2f8ad3f0ad | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-LINGAUSSREFERENCE-01 | the function `_lingauss_reference` | not yet stated | `hpc/smoke_test_npe.py`, `_lingauss_reference` | 4f8e2bce1ed33ce9 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-T6CORRECTNESSANCHOR-01 | the function `t6_correctness_anchor` | not yet stated | `hpc/smoke_test_npe.py`, `t6_correctness_anchor` | 8b34180605095759 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-T7ENSEMBLEISMIXTURE-01 | the function `t7_ensemble_is_mixture` | not yet stated | `hpc/smoke_test_npe.py`, `t7_ensemble_is_mixture` | 4161d69c4386da3b | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-T8ENDTOENDSHAPES-01 | the function `t8_end_to_end_shapes` | not yet stated | `hpc/smoke_test_npe.py`, `t8_end_to_end_shapes` | 88f4315ef4647698 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-T9SBCRANKS-01 | the function `t9_sbc_ranks` | not yet stated | `hpc/smoke_test_npe.py`, `t9_sbc_ranks` | 92f56bceb1378e45 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTNPE-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_test_npe.py`, `main` | d5ec4a888afe0081 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_test_regions.py`, `<module>` | ffdb53880fea4696 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_test_regions.py`, `check` | 5321812d882146b6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-RUN-01 | the function `run` | not yet stated | `hpc/smoke_test_regions.py`, `run` | 80335b52ca6f36ae | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-PRIORMEANSD-01 | the function `prior_mean_sd` | not yet stated | `hpc/smoke_test_regions.py`, `prior_mean_sd` | 4f8e5e44ffa590be | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-MAKEBENCH-01 | the function `make_bench` | not yet stated | `hpc/smoke_test_regions.py`, `make_bench` | 101d0d7d73dc4791 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-MAKERECORDING-01 | the function `make_recording` | not yet stated | `hpc/smoke_test_regions.py`, `make_recording` | 376770048a24e0f6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-MAKECOHORT-01 | the function `make_cohort` | not yet stated | `hpc/smoke_test_regions.py`, `make_cohort` | 1f6e36d41c1ddfe8 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-MAKECONTRACT-01 | the function `make_contract` | not yet stated | `hpc/smoke_test_regions.py`, `make_contract` | 99a0f9e982fa4ef1 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-R0PLUMBING-01 | the function `r0_plumbing` | not yet stated | `hpc/smoke_test_regions.py`, `r0_plumbing` | 39f83878acdde949 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-R1CALIBRATIONHITSTARGET-01 | the function `r1_calibration_hits_target` | not yet stated | `hpc/smoke_test_regions.py`, `r1_calibration_hits_target` | 8034c60972d7d43b | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-R2MONOTONEINTARGETMASS-01 | the function `r2_monotone_in_target_mass` | not yet stated | `hpc/smoke_test_regions.py`, `r2_monotone_in_target_mass` | 760f29c749b32eed | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-R3UNIONISCONSERVATIVE-01 | the function `r3_union_is_conservative` | not yet stated | `hpc/smoke_test_regions.py`, `r3_union_is_conservative` | 065d0ed0a37161cd | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-R4COVERAGEMATCHESTARGET-01 | the function `r4_coverage_matches_target` | not yet stated | `hpc/smoke_test_regions.py`, `r4_coverage_matches_target` | ed4c4ab78021799e | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-R5UNIONACROSSRECORDINGS-01 | the function `r5_union_across_recordings` | not yet stated | `hpc/smoke_test_regions.py`, `r5_union_across_recordings` | 5a03627cc74e00c6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-R6SHRINKAGE-01 | the function `r6_shrinkage` | not yet stated | `hpc/smoke_test_regions.py`, `r6_shrinkage` | 9a461470a765d70e | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-R7PRECONDITIONS-01 | the function `r7_preconditions` | not yet stated | `hpc/smoke_test_regions.py`, `r7_preconditions` | 010e2bcc5e31ce24 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-R8ENDTOENDIO-01 | the function `r8_end_to_end_io` | not yet stated | `hpc/smoke_test_regions.py`, `r8_end_to_end_io` | 8c32bd1b466d179c | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTREGIONS-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_test_regions.py`, `main` | ee8055e2beef8ab3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTRUNCATE-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_test_truncate.py`, `<module>` | 66ba42b2c3084183 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTRUNCATE-FORWARD-01 | the function `_forward` | not yet stated | `hpc/smoke_test_truncate.py`, `_forward` | e5711f12c6ea1dba | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTRUNCATE-BUILDFIXTURE-01 | the function `build_fixture` | not yet stated | `hpc/smoke_test_truncate.py`, `build_fixture` | b566d97026771396 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTRUNCATE-RUNCLI-01 | the function `run_cli` | not yet stated | `hpc/smoke_test_truncate.py`, `run_cli` | d750f910eefdc97c | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTRUNCATE-BOUNDS-01 | the function `bounds` | not yet stated | `hpc/smoke_test_truncate.py`, `bounds` | 520e3f05893806ec | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTRUNCATE-CHECKBOX-01 | the function `check_box` | not yet stated | `hpc/smoke_test_truncate.py`, `check_box` | 2c18f8a2fd0655fd | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTRUNCATE-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_test_truncate.py`, `main` | 21cea9bed758864d | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_test_tune.py`, `<module>` | dc500d4261799c72 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-FAKECONTRACT-CLASS-01 | the class `_FakeContract`: its own statements | not yet stated | `hpc/smoke_test_tune.py`, `_FakeContract.<class>` | 915a4fc280c1ff46 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-FAKECONTRACT-INIT-01 | the method `_FakeContract.__init__` | not yet stated | `hpc/smoke_test_tune.py`, `_FakeContract.__init__` | 51e3f42e1571cda0 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-FAKECONTRACT-P-01 | the method `_FakeContract.p` | not yet stated | `hpc/smoke_test_tune.py`, `_FakeContract.p` | b86db421760bdd5e | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-FAKECONTRACT-TODICT-01 | the method `_FakeContract.to_dict` | not yet stated | `hpc/smoke_test_tune.py`, `_FakeContract.to_dict` | 0db6e15d9ea3b7be | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-FAKEBANK-01 | the function `_fake_bank` | not yet stated | `hpc/smoke_test_tune.py`, `_fake_bank` | 1adb8e150d1834c3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-UNIFORMLOGPROB-01 | the function `_uniform_log_prob` | not yet stated | `hpc/smoke_test_tune.py`, `_uniform_log_prob` | b154501b23858643 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-GAUSSIANLOGPROB-01 | the function `_gaussian_log_prob` | not yet stated | `hpc/smoke_test_tune.py`, `_gaussian_log_prob` | 2e05d3086be148d0 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS1PRIORFLOOR-01 | the function `test_S1_prior_floor` | not yet stated | `hpc/smoke_test_tune.py`, `test_S1_prior_floor` | 560b1ea38edc80a8 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS2INFORMATIONGAINPOSITIVE-01 | the function `test_S2_information_gain_positive` | not yet stated | `hpc/smoke_test_tune.py`, `test_S2_information_gain_positive` | 300dad34616897a4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS3JENSENBOUND-01 | the function `test_S3_jensen_bound` | not yet stated | `hpc/smoke_test_tune.py`, `test_S3_jensen_bound` | 6291d00f3b891c85 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS4SPLITISGROUPDISJOINT-01 | the function `test_S4_split_is_group_disjoint` | not yet stated | `hpc/smoke_test_tune.py`, `test_S4_split_is_group_disjoint` | 280bbe1f2013cb3a | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS5SHAPEAGNOSTIC-01 | the function `test_S5_shape_agnostic` | not yet stated | `hpc/smoke_test_tune.py`, `test_S5_shape_agnostic` | 666abd57c9ebbd17 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS6LEDGERROUNDTRIP-01 | the function `test_S6_ledger_roundtrip` | not yet stated | `hpc/smoke_test_tune.py`, `test_S6_ledger_roundtrip` | 55ebae54c717d46c | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS7SEARCHSPACEANDWARMSTART-01 | the function `test_S7_search_space_and_warm_start` | not yet stated | `hpc/smoke_test_tune.py`, `test_S7_search_space_and_warm_start` | a2831b8fca2f9345 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS8ESCALATIONRULE-01 | the function `test_S8_escalation_rule` | not yet stated | `hpc/smoke_test_tune.py`, `test_S8_escalation_rule` | b879fef268ab4635 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS9GATESCANFAIL-01 | the function `test_S9_gates_can_fail` | not yet stated | `hpc/smoke_test_tune.py`, `test_S9_gates_can_fail` | 368308bcf720cd47 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS10LEARNINGCURVESUBSAMPLE-01 | the function `test_S10_learning_curve_subsample` | not yet stated | `hpc/smoke_test_tune.py`, `test_S10_learning_curve_subsample` | 9e63e38dba550604 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS13DEFAULTSDONOTDRIFT-01 | the function `test_S13_defaults_do_not_drift` | not yet stated | `hpc/smoke_test_tune.py`, `test_S13_defaults_do_not_drift` | 24edf6c69b065f04 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS14C2STSANITY-01 | the function `test_S14_c2st_sanity` | not yet stated | `hpc/smoke_test_tune.py`, `test_S14_c2st_sanity` | 408518b5970102b0 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS15MODERECOVERYDETECTSADROPPEDMODE-01 | the function `test_S15_mode_recovery_detects_a_dropped_mode` | not yet stated | `hpc/smoke_test_tune.py`, `test_S15_mode_recovery_detects_a_dropped_mode` | b9d39f9f7df07127 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS16BENCHMARKFLOORANDCONTRACT-01 | the function `test_S16_benchmark_floor_and_contract` | not yet stated | `hpc/smoke_test_tune.py`, `test_S16_benchmark_floor_and_contract` | 0e4992663cf6dd0d | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS17BENCHMARKPRIORMATCHES-01 | the function `test_S17_benchmark_prior_matches` | not yet stated | `hpc/smoke_test_tune.py`, `test_S17_benchmark_prior_matches` | 949d35934b420849 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS11TRAINANDEXTEND-01 | the function `test_S11_train_and_extend` | not yet stated | `hpc/smoke_test_tune.py`, `test_S11_train_and_extend` | 9da5e38afc61cc88 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS12MIXTUREMATCHESENSEMBLE-01 | the function `test_S12_mixture_matches_ensemble` | not yet stated | `hpc/smoke_test_tune.py`, `test_S12_mixture_matches_ensemble` | 335924fafcfa3798 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS18FOURWAYSPLIT-01 | the function `test_S18_four_way_split` | not yet stated | `hpc/smoke_test_tune.py`, `test_S18_four_way_split` | cf7c1b6bfa70745c | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS19THREEWAYHASHISUNCHANGED-01 | the function `test_S19_three_way_hash_is_unchanged` | not yet stated | `hpc/smoke_test_tune.py`, `test_S19_three_way_hash_is_unchanged` | e764ccdf0d9ad44e | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS20CONTROLPVALUEISCALIBRATED-01 | the function `test_S20_control_pvalue_is_calibrated` | not yet stated | `hpc/smoke_test_tune.py`, `test_S20_control_pvalue_is_calibrated` | bd7a350816e4bd30 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-TESTS21MEANPLUS3SDISNOTATAIL-01 | the function `test_S21_mean_plus_3sd_is_not_a_tail` | not yet stated | `hpc/smoke_test_tune.py`, `test_S21_mean_plus_3sd_is_not_a_tail` | cc4adc3d01859ebd | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKETESTTUNE-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_test_tune.py`, `main` | 149858d482de0177 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESS-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_witness.py`, `<module>` | 77df95b8919bcf6c | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESS-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_witness.py`, `check` | 44a602695a2bb4b3 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESS-SPHEREBLOB-01 | the function `sphere_blob` | not yet stated | `hpc/smoke_witness.py`, `sphere_blob` | c5081567b7d24ba7 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESS-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_witness.py`, `main` | 0a3c7757570ac1c4 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSHEAT-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_witness_heat.py`, `<module>` | 70916665e56c9a23 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSHEAT-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_witness_heat.py`, `check` | af4824b072173910 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSHEAT-SPHEREBLOB-01 | the function `sphere_blob` | not yet stated | `hpc/smoke_witness_heat.py`, `sphere_blob` | c5081567b7d24ba7 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSHEAT-NAIVEFIELD-01 | the function `naive_field` | not yet stated | `hpc/smoke_witness_heat.py`, `naive_field` | dbf49022cf728f80 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSHEAT-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_witness_heat.py`, `main` | 6b257f7e16395090 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSNULL-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_witness_null.py`, `<module>` | 658750e712b004c6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSNULL-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_witness_null.py`, `check` | af4824b072173910 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSNULL-BLOB-01 | the function `blob` | not yet stated | `hpc/smoke_witness_null.py`, `blob` | de8fc2fbb6bfc156 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSNULL-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_witness_null.py`, `main` | cfb5c4ce37d88479 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSRUN-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_witness_run.py`, `<module>` | 8fdd319ba39dbaee | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSRUN-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_witness_run.py`, `check` | af4824b072173910 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSRUN-SPHEREBLOB-01 | the function `sphere_blob` | not yet stated | `hpc/smoke_witness_run.py`, `sphere_blob` | c5081567b7d24ba7 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSRUN-MAKEFIXTURE-01 | the function `make_fixture` | not yet stated | `hpc/smoke_witness_run.py`, `make_fixture` | 8d700bf52a355e11 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSRUN-RUNDRIVER-01 | the function `run_driver` | not yet stated | `hpc/smoke_witness_run.py`, `run_driver` | 6f8e3809e1c0da6b | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSRUN-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_witness_run.py`, `main` | ab03133c5f9234f2 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSSLICES-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/smoke_witness_slices.py`, `<module>` | 9b01c206bdd78a23 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSSLICES-CHECK-01 | the function `check` | not yet stated | `hpc/smoke_witness_slices.py`, `check` | af4824b072173910 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSSLICES-SPHEREBLOB-01 | the function `sphere_blob` | not yet stated | `hpc/smoke_witness_slices.py`, `sphere_blob` | c5081567b7d24ba7 | 2027-01-02, 5b3d3418 | C2 |
| HPC-SMOKEWITNESSSLICES-MAIN-01 | the function `main` | not yet stated | `hpc/smoke_witness_slices.py`, `main` | ed96bb4eef1b5eb7 | 2027-01-02, 5b3d3418 | C2 |
| HPC-WITNESSRUN-MODULE-01 | the module's own statements (imports, constants, what runs at import) | not yet stated | `hpc/witness_run.py`, `<module>` | cbebd7e15bb073c6 | 2027-01-02, 5b3d3418 | C2 |
| HPC-WITNESSRUN-JSONABLE-01 | the function `_jsonable` | not yet stated | `hpc/witness_run.py`, `_jsonable` | 36a08a59b1cef6eb | 2027-01-02, 5b3d3418 | C2 |
| HPC-WITNESSRUN-VERDICT-01 | the function `_verdict` | not yet stated | `hpc/witness_run.py`, `_verdict` | f9087b99090c9006 | 2027-01-02, 5b3d3418 | C2 |
| HPC-WITNESSRUN-MAIN-01 | the function `main` | not yet stated | `hpc/witness_run.py`, `main` | b19ddf981e29d5c3 | 2027-01-02, 5b3d3418 | C2 |

## 2. History

| Code | Date | Commit | Decision | What changed | Evidence | Results produced with it |
|---|---|---|---|---|---|---|

## 3. Rewrites without a new revision

| Code | Date | Commit | What was rewritten | Evidence that no result changed |
|---|---|---|---|---|

## 4. Retired

| Code (last revision) | Retired on | Commit | Decision | What replaced it, or why it went |
|---|---|---|---|---|

## 5. Not registered

| File | Definition | Why it has no code |
|---|---|---|
