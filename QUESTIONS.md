# Questions

## H1: Gate direction for replayer replies (answered 2026-11-21)

FR-001 sends every datagram through a gate; FR-004 disallows arguments, but OSC
replies must contain arguments. Options: distinguish no-argument requests from
replies to originating localhost clients, validating each reply against the
replayer's approved data; forbid arguments in every direction (blocks replayer).
Recommendation: distinguish directions and keep one mandatory transport gate.
Answer: separate request/reply rules. Requests keep the strict no-argument gate;
replies go only to originating localhost clients and must match approved data.

## H2: Current snapshot signature and JSON leaf encoding (answered 2026-11-21)

The 3.1 manual's p.260 diagram uses snapshot.9 and an older development firmware.
It does not establish the signature emitted by firmware 3.1.2 or all JSON leaf
encodings. Options: allow an isolated, explicitly assumed synthetic snapshot.9
fixture carrying target metadata 3.1.2; hold snapshot-dependent work until current
primary evidence is available. Recommendation: allow the guarded synthetic
assumption without claiming compatibility. Answer: allow guarded synthetic
assumption. Only synthetic snapshot.9 inputs with target metadata 3.1.2 are
accepted by the assumed-compatibility boundary; real/current-format compatibility
is still Unknown and unclaimed.

Follow-up, 2026-12-06: the owner pinned the target console to its installed
firmware 3.0.5 and supplied two private native exports from it. They show
`snapshot.10`, `creator_fw` as the full build string `3.0.5-0-g0c2b9d4a:release`,
an optional `scopes` section and boolean mutes. The owner approved updating the
synthetic profile to that shape. `snapshot.9` is no longer accepted. Real files
are still refused; accepting them is a separate decision.

## H3: Numeric response regeneration (answered 2026-12-07 for faders)

The OSC examples show display/raw/value triples, but a JSON number by itself
does not establish its normalised raw value. Options: regenerate only documented
cases with complete conversions; accept a named synthetic assumption for others;
leave unsupported numeric leaves silent and logged. Recommendation: documented
cases only, with recorded replies preferred and unsupported values logged. No
general float normalisation rule is selected. Follow-up: exact channel-1 examples
-144.0/-1.0/3.0/4.0 are supported. The prior channel-1 0.0 assumption was removed
because that printed example belongs to channel 2.

Answer (owner, 2026-12-07): five printed fader examples across the V3.0.5-1 and
V3.1.0 manuals (-3, -2, -1, +3 and +4 dB) all fit raw = (dB + 30) / 40. The
replayer uses that line between -10 and +10 dB, for values with at most one
decimal, display text with one decimal; -144 is "-oo"/0.0. It is an inference,
not a stated formula. Other levels, and every other numeric leaf, stay silent.
A live reply carries dB directly, so clients never need the conversion.

## WT-1: Review Wing Tools before snapshot comparison (answered 2026-11-21)

See specs/001-wing-recorder/wing-tools-evaluation.md. The public precomputed demo was exercised on Linux, build v3.1-46; controlled synthetic-file
comparison was not run: the service requires a paid account and hosted uploads.
Options: owner arranges a licensed hosted synthetic evaluation; obtain offline
access/permission; release an independently designed local comparison after
reviewing the incomplete evaluation. Recommendation: licensed evaluation if
hosted use is acceptable, otherwise request offline access.
Answer: after reviewing the written evaluation and follow-up summary, the owner
authorised the independently designed offline snapshot comparison on synthetic
fixtures. This selects the local implementation route. It does not claim that
Wing Tools' engine was validated, or authorise hosted uploads, paid access,
real-file compatibility or device traffic. H2's existing success guard remains.

## H4: Real-device release and traffic budget (held)

Options: maintain an empty real-device allow-list; authorise a supervised small
read set after firmware/model evidence and a measured budget. Recommendation:
keep it empty throughout Tier A. Live client, tree walking and write operations
are held; they are not scaffolded here. Documentation-only candidates go in the
proposed-allow-list note, never the runtime data file.

## H5: libwing licence metadata (non-blocking)

libwing 1.0.6 metadata says MIT; its repository LICENSE is Apache-2.0. Options:
obtain clarification before future reuse; choose another native library.
Recommendation: no dependency for Tier A, because libwing implements no OSC.

## C1 — Numeric representation in comparisons (answered 2026-11-21; superseded by H7, 2026-12-06)

JSON uses one number grammar; the existing decoded-evidence check preserves
Python integer/float representation. Options: count 1 versus 1.0 as different,
or normalize mathematically equal numbers. Recommendation: preserve the decoded
representation, consistent with existing evidence validation. Answer: owner
accepted the recommendation. Compare 1 versus 1.0 as different, preserving both
decoded types and values. This is an owner policy, not a requirement of the RFC.

## C2 — Every identifier ignored (answered 2026-11-21)

Options: refuse because nothing remains to compare, or return identical with
zero compared and an explicit ignored count. Recommendation: refuse, avoiding a
success assertion without compared evidence. Answer: owner accepted the
recommendation. Raise FileError with a clear nothing-left-to-compare message;
CLI returns the existing file/validation failure status 6, never identical.

## H6 — Boolean mute in snapshots versus OSC mute replies (answered 2026-12-06)

Real 3.0.5 snapshots store `mute` as `true`/`false`. The manual's OSC example
reply for `/ch/1/mute` is `sfi` with `"1"`, `1.0`, `1`. No document read so far
links the two. The replayer therefore no longer regenerates a mute reply from a
snapshot; it stays silent and logs, as for other undocumented conversions.
Recorded captures still replay their mute replies. Options: (a) map `true` to
the documented `1` reply and `false` to `0`, as a named assumption until a
supervised read confirms it; (b) wait for the 3.0.5 manual or a supervised read.
Recommendation: (a), because both directions are printed in the manual and the
mapping is the obvious one, marked as an assumption until confirmed on the rig.
Answer: (a). Snapshot `true`/`false` maps to the documented `1`/`0` replies, for
snapshots only; capture values are decoded OSC and are not converted. The
mapping stays an assumption until a supervised read confirms it.

## H7 — Numbers change JSON type with their value (answered 2026-12-06)

In the real 3.0.5 exports, faders read `-0.200000763` (float) on one channel and
`0` or `-144` (integer) on others. The console appears to drop `.0` from whole
numbers. Under C1, `0` and `0.0` compare as different, and `plant` requires the
same JSON type, so it cannot plant `-20.5` into a fader saved as `-144`. Options:
(a) keep C1 and the plant rule (exact representation); (b) compare numbers by
value, and let `plant` swap between integer and float for numeric leaves.
Recommendation: (b). A fader moved from -0.5 to 0 is a real change; one saved as
`0` against `0.0` is not, and real files will produce exactly that.
Answer: (b). Numbers compare by value; booleans and strings stay exact. A
difference shows both values as written. `plant` may switch a number between
whole and decimal form. This supersedes C1.

## H8 — Default comparison scope (answered 2026-12-06)

Two saves of one scene in the real exports differ only in `created`,
`active_scene` and an added `scopes` section. Today Huey reports those as
differences unless ignored (README shows how). Options: (a) keep comparing the
whole file; (b) compare settings sections only by default (`ae_data`, `ce_data`,
`ae_globals`, `ce_globals`) and show metadata and scopes separately.
Recommendation: (b), so "no settings changed" is the plain answer for that case.
Answer: (b). Only the settings sections decide the status and the counts;
differences elsewhere are listed under `outside_settings`. Ignores apply to
settings.

## H9 — Reading real snapshots (answered 2026-12-06)

Options: (a) keep refusing real files; (b) let `inspect` and `compare` read them,
keeping `plant` and `replay` synthetic-only; (c) accept real files everywhere.
Recommendation: (b): planting stamps output `SYNTHETIC`, which would disguise
real data, and the replayer serves identity on the network. Answer: the owner
approved reading real files; implemented as (b). Format, model and firmware
checks still apply.

## H10 — Bus mute reply form (answered 2026-12-07)

The manual prints a reply only for channel mutes (`,sfi`: text, float, 0/1).
Its tables give bus mutes the same type (`I 0..1`, V3.0.5-1 p.49). Owner
decision: the replayer answers `/bus/1/mute` to `/bus/16/mute` in the channel
form, an assumption until a supervised read confirms it. Bus levels and names
are served too (H3 for levels).

## H11 — Localhost read client (released 2026-12-07)

Owner release: a read client for identity and vetted single reads, localhost
only. It crosses the same final gate, so it reaches numeric 127.0.0.1 only.
The real-device allow-list stays empty until the owner signs specific entries
(H4).

## H12 — First real-console operation (signed 2026-12-07)

Owner sign-off, in writing: one identity read (`/?`), retried at most once, to
the single console address set in the caller's configuration, private IPv4 LAN
addresses only, at a supervised rehearsal with someone listening and the usual
control apps connected. The address is configuration, not part of the
allow-list. Nothing else is signed. The traffic budget (H4) stays open.

