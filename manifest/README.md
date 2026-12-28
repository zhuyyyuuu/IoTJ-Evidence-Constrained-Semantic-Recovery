# Implementation manifest

`implementations_28.csv` is the fixed 28-implementation manifest from the paper's evaluation table:

- 15 MQTT, 8 CoAP, 5 DDS implementations;
- 9 languages;
- 4 implementation types;
- LOC and GitHub stars as reported in the paper (stars checked October 27, 2026);
- git revisions used for the frozen source scopes.

`upstream_repositories.csv` provides the corresponding public repository links for cloning. Third-party source code is not redistributed in this artifact. The revision column in `implementations_28.csv` is the manifest revision; the gmqtt value follows the paper's revision table.

The E1 tables in `../data/` use lowercase implementation keys (`impl_key`-style names). Use the manifest implementation names for reading and the E1 `implementation` column for table joins.
