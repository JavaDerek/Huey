# Proposed supervised reads — documentation only, not released

Target for review: **WING Rack, firmware 3.0.5** (the default target firmware
setting). The V3.0.5-1 manual covers "Wing FW 3.0.5 and above"; no live exchange
with a 3.0.5 console has been recorded. The runtime file has
**zero real-device entries**. This note is not sign-off and enables nothing.

Source: WING Remote Protocols V3.0.5-1, SHA-256
`17e1a2eca918c2901ad52a4c66c2aca050b1a2f8237b7a6cd573eeffca0866d4`, the copy
bundled with the libwing crate on docs.rs. Page numbers below are from that edition.
Every proposed request is address-only with no type tag/arguments; every address
is fully spelled out, without patterns or special syntax. Destination would be
the single explicitly configured console address at UDP 2223, subject to owner
approval. No discovery broadcast is proposed. The example indices are generic,
not a statement about anyone's channel or bus assignments.

| Operation | Canonical address | Documentary evidence | Target-device evidence |
| --- | --- | --- | --- |
| Identity | `/?` | p.18, exact example | Missing for Rack 3.0.5 |
| Mute check | `/ch/1/mute` | pp.18–22 exchanges; p.42 table | Missing |
| Monitor bus mute | `/bus/1/mute` | p.49 table | Missing |
| Monitor bus level | `/bus/1/fdr` | p.49 table | Missing |
| Source group | `/ch/1/in/conn/grp` | p.41 table | Missing |
| Source group index | `/ch/1/in/conn/in` | p.41 table | Missing |
| Send enabled | `/ch/1/send/1/on` | p.44 table | Missing |
| Send level | `/ch/1/send/1/lvl` | p.44 table | Missing |

Before any live entry: owner selects the actual minimal checks/addresses, verifies
installed model/firmware, signs the exact operations and destination, and supervises
a measured small-read trial while audio and another control client are active.
The traffic budget, retry limits and late-reply window remain undecided (H4).
No polling/client code is built here. Existing subscriptions must stay unaffected;
only hardware can establish that. A few vetted reads cannot certify a whole rig.

Never propose subscription addresses, redirected ports, node wildcards, string
queries, hash aliases, bundles, tree walks, meters, writes or library actions.

Additional generic candidates in the V3.0.5-1 edition: output patch
`/io/out/LCL/1/grp` and `/io/out/LCL/1/in` (p.39); read-only status
`/$stat/sc_stat`, `/$stat/rtcerr` (p.29) and `/$syscfg/opt_mod` (p.34). The manual
notes (p.11) that the console clock is kept by a super-capacitor and is likely to
be lost after about two weeks off mains.

H3 evidence in this edition: fader reads appear as text, normalised raw and dB
(-oo/0.0000/-144, -1.0/0.7250, -2.0/0.7000, -3.0/0.6750; pp.18–21). No conversion
formula is stated.
