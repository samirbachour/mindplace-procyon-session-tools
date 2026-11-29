# Public release preparation

The original ZIP from November 29, 2026 was retrieved and checked by SHA-256:
`cb1ea48ec480d0ef205c8986f6aa61944b3c9fa7ec9e3e17b0e2918a8ea6957d`.

The public tree contains the complete 48 custom session pairs, album list, current readback archive, compiler artifacts, guide PDF, source, and audits. To protect local information, the previous device-bank backup and private workstation paths were removed from this copy. The optional guide builder's defaults were made portable. No session binary, album list, guide PDF, current archive or compiled transfer artifact was altered.

A fresh run of the original album generator against the redacted source snapshot reproduced all 97 editable source/album-list files byte-for-byte and the public manifest's contents. The validation report was regenerated. Source snapshot and manifest hashes before/after redaction:

| File | Original SHA-256 | Public SHA-256 |
| --- | --- | --- |
| Reference_Input.json | 29626477173bc0384c1cf4552c4bf56e872d51e2ab28e55756d5bcb63d28f977 | cb78b3216808587d6bae4bbe321e30749704bb68717728136dcc134cd3abbe05 |
| Manifest.json | 5403c80b1be786773f96ba09e602eeb4ed0d3fcf5232afa4541ddffd59ab850d | b01df976ae094bfec69b47d96aae28c82215d61b9cfb860c1d5edc1eb19def0c |
| build_album.py | 3e867800c47affc30aa8692eb5ae9949200027355d1d08b4b1c9571e5442bc52 | 3e867800c47affc30aa8692eb5ae9949200027355d1d08b4b1c9571e5442bc52 |
| build_guide.py | fc0922bc084003702f6d321bd0262d17058417b57c2e6011c2ec5e977bdf7103 | c0d9b247b94200059224588dbc2beaeab485fa7b713fa19fd4afd1900d04c9f3 |

The original guide-validation report identifies the original manifest hash. Its session data is unchanged. No new hardware test was performed for this publication; the November 29 installation and device-readback evidence is preserved.
