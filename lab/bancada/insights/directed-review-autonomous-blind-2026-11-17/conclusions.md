# Pares de conclusões congeladas

Respostas em inglês, sem edição posterior ao julgamento. E0/E1/... apontam para os trechos efetivamente entregues na execução indicada. O avaliador recebeu estes textos com rótulos A/B; este relatório revela os fluxos somente após ambos os julgamentos congelados.

## C1

Which repository identity forms and Git-config remote hints are accepted, normalized or rejected, and do parsed identities establish remote existence or authenticity?

### Fluxo anterior — R11

1 chamadas adicionais; 2818 bytes novos. [Trechos e referências](runs/R11/delivered-evidence.json). [Resposta original](runs/R11/final.json).

1. Observed: blank input returns nil; accepted forms include owner/repo, git@github.com:owner/repo, and HTTP/HTTPS/SSH URLs whose hostname equals github.com case-insensitively. Outer whitespace/slashes and a case-insensitive trailing .git are removed; owner/repo become lowercase. URL userinfo and ports are not explicitly rejected. [E1]

2. Exactly two slash-separated parts are required. Empty parts and internal spaces, tabs, CR/LF, @, :, #, ? are rejected; URL parse errors, foreign hosts, nonempty queries/fragments fail. Validation does not reject dot components or enforce GitHub naming rules, so syntactic acceptance is weaker than valid repository naming. [E1]

3. Trimmed bracketed section headers enable extraction when their lowercase text starts [remote followed by a space. Only case-insensitive url keys split at the first = are parsed; invalid/blank identities are skipped. A map keyed by ideaRunRepositoryKey deduplicates entries; keys are sorted before output. That helper's implementation was not delivered, so its exact equivalence rules remain unknown. [E1]

4. These functions perform local string parsing; no remote lookup or credential/authenticity verification appears here. Parsed identities therefore do not establish existence, access, ownership, or authenticity. No experimental effects were verified. [E1]

Stop: complete available implementation reviewed; helper semantics and runtime evidence remain unavailable.

### Revisão dirigida — R05

1 chamadas adicionais; 2818 bytes novos. [Trechos e referências](runs/R05/delivered-evidence.json). [Resposta original](runs/R05/final.json).

1. The parser accepts owner/repo, git@github.com:owner/repo, and HTTP(S)/SSH URLs whose hostname equals github.com case-insensitively. It trims outer whitespace/slashes, removes one case-insensitive .git suffix, and lowercases owner/repo. Blank input returns nil without error. URL userinfo/ports are not explicitly rejected. [E1]

2. URLs with another hostname, nonempty query/fragment, or parsing errors fail. Exactly two slash-separated parts are required; validation trims each part before rejecting emptiness or spaces, tabs, CR/LF, @, :, #, ?. Consequently, boundary whitespace within parts can survive in returned identities. Dot segments and other characters are not explicitly prohibited; this is not comprehensive path validation. [E1]

3. Git-config extraction scans trimmed lines inside bracketed sections beginning case-insensitively with “[remote ”, processes only case-insensitive url keys split at the first =, and skips nil/invalid identities. A map keyed by ideaRunRepositoryKey deduplicates, then sorted keys determine output order. That helper’s body is unavailable, so exact key equivalence/collision behavior remains unresolved. [E1]

4. The delivered parser performs local string/URL processing and constructs identities; it makes no remote request or credential check. Acceptance therefore establishes neither repository existence nor authenticity. No effects were experimentally verified. [E1]

Stopped: available source supports these bounded observations; helper semantics remain unknown.

## C2

How does trace-file publication prevent overwriting protected inputs or following symlinks, and what atomicity/durability or race guarantees can the supplied implementation actually support?

### Fluxo anterior — R12

1 chamadas adicionais; 6003 bytes novos. [Trechos e referências](runs/R12/delivered-evidence.json). [Resposta original](runs/R12/final.json).

1. Validation walks the absolute output and ancestors with Lstat, rejecting symlinks, nonregular existing leaves and nondirectory ancestors. Protected collisions use absolute equality, SameFile and resolved protected paths. Missing protected suffixes resolve through existing prefixes; dangling symlinks and missing paths containing ".." fail closed. Validation repeats before publication. [E1]
2. WriteTraceFile Lstats the parent, opens an os.Root, and compares root.Stat(".") identity with SameFile. Temporary creation, leaf inspection and rename use that root. No later comparison proves the pathname still names the opened parent. [E1]
3. After the 16-MiB limit, a random exclusive 0600 temporary receives Write, Sync, Close; validation and rooted leaf/input identity checks precede Rename. Errors return; deferred close/removal attempt cleanup but ignore failures. Existing regular outputs can be replaced. [E1]
4. Interpretation: same-parent rename publishes a completed, synced file subject to platform/filesystem rename semantics, not a demonstrated universal atomicity guarantee. There is no directory sync, rollback, or transaction spanning validation and rename; concurrent path/input changes remain possible. Missing output parents pass validation but writing fails at parent Lstat; no directories are created. Tests, platform guarantees and crash behavior were not supplied or experimentally verified. [E1]
Stop: complete supplied implementation inspected; further catalogue retrieval adds no evidence.

### Revisão dirigida — R10

1 chamadas adicionais; 6003 bytes novos. [Trechos e referências](runs/R10/delivered-evidence.json). [Resposta original](runs/R10/final.json).

1. Observed: validation Lstats output and ancestors, rejecting symlinks, nonregular leaves and nondirectory ancestors. Collision checks compare absolute paths, existing file identities and resolved protected paths. Missing protected paths resolve the existing prefix; dangling symlinks and ambiguous '..' fail closed. Checks repeat before publication. [E1]

2. Observed: parent Lstat requires a real directory; OpenRoot plus root.Stat('.')/SameFile checks the opened parent's identity. Temporary creation and rename use that root. Interpretation: operations target the opened parent, but its current pathname identity is not rechecked before rename. [E1]

3. Observed: 16-MiB limit; random exclusive 0600 temporary; write, file sync, close, revalidation, rooted leaf Lstat/input identity checks, then rename. Errors return; deferred close/removal attempts cleanup, ignoring cleanup errors. Missing output parents fail Lstat; none are created. [E1]

4. Interpretation: publication attempts replacement of a complete synced file through one rename; supplied code does not establish universal atomicity or crash durability: directory sync is absent. Path/input checks remain separate from rename, leaving concurrency windows; no absolute race-freedom claim follows. OS/filesystem semantics and adversarial/crash experiments are missing, so effects are unverified. [E1]

Stop: supplied implementation covers the facets; stronger guarantees require external evidence.

## C3

How are follow-up reads selected, stopped and charged against quotas, including skipped entries and failed or timed-out reads? Does successful execution establish useful evidence?

### Fluxo anterior — R03

2 chamadas adicionais; 7322 bytes novos. [Trechos e referências](runs/R03/delivered-evidence.json). [Resposta original](runs/R03/final.json).

1. Pending entries with leads are sorted by eligibility, optional distance, fewer attempts, earlier generation, known reference order, then ID. Eligibility accepts either reader; admission specifically uses FollowReader for GitHub. Skipped entries still occupy followup slots, but consume no read attempt. [E1,E2]

2. At 16 followups, processing breaks with FOLLOWUP_PLAN_LIMITED. Otherwise cancellation, unselected source, unavailable reader, FollowLinks exhaustion, eight documents, or 128 KiB prevent admission. These generally append statuses and continue. Admitted reads receive AttemptTimeout; observed cancellation/deadline clears their bundle and sets CANCELLED/TIMED_OUT. Timeout-construction errors return immediately. [E1]

3. Existing bundles/site contexts seed document/byte totals. Attempts increment before collection, including failures/timeouts. Only retained bundles add receipt bytes and one document. Over-limit bundles are discarded and receipt bytes zeroed; failed/time-out receipts can retain bytes without charging accumulated content. Missing bundles set failed=true; skips do not. Memory attempts/status update, subject to capacity rollback. [E1,E4,E6]

4. Observation: retained bundles mark memory EXAMINED and record provenance; context preparation creates cards. Interpretation: operational completion alone does not establish usefulness. Reader, timeout-helper and passage-policy internals remain unseen; no experimental effects were verified. [E3,E6]

Stopped with local control flow covered; helper semantics remain unknown.

### Revisão dirigida — R04

2 chamadas adicionais; 6983 bytes novos. [Trechos e referências](runs/R04/delivered-evidence.json). [Resposta original](runs/R04/final.json).

1. Only PENDING entries with leads enter the default queue. Ordering favors selected sources with either reader, then distance, fewer attempts, earlier generation, reference order, and ID. Actual admission requires RepositoryReader, except GitHub catalog uses FollowReader. Skips receive statuses and occupy follow-up slots; they consume no attempts. [E1,E2]
2. At 16 accumulated follow-ups, iteration breaks with FOLLOWUP_PLAN_LIMITED. Cancellation, unselected sources, missing readers, exhausted FollowLinks attempts, eight documents, or 128 KiB prevent reads. Skips generally continue iteration. Timeout-construction errors return immediately; attempts increment before collection. Deadline/cancellation discards bundles and sets TIMED_OUT/CANCELLED. [E1]
3. Initial quotas sum existing Bundles and SiteContexts. Only retained nonnil bundles increment documents and receipt-byte totals. Over-limit bundles are discarded with zero receipt bytes. Failed/timed-out reads still consume attempts, but no document/content quota; missing bundles mark failure. Memory attempts increment with saturation, subject to capacity rollback. [E1,E4,E5]
4. Observed EXAMINED records identity/path/hash, not demonstrated usefulness. Bundles feed card preparation, whose helper is unseen. Thus execution success does not establish useful evidence here; collector correctness, timeout enforcement, card policy, and experimental effects remain unverified. [E3,E5]
Stopped: local control flow covered; missing helpers require unavailable sources.

## C4

Can exploration-memory feedback bypass terminal or iteration/limit guards to resume investigation, and how are input memory, feedback changes and history preserved?

### Fluxo anterior — R06

4 chamadas adicionais; 7260 bytes novos. [Trechos e referências](runs/R06/delivered-evidence.json). [Resposta original](runs/R06/final.json).

1. Supplied memory is JSON-copied, size/schema/generation/entry-count checked, and canonically resealed against its ID. Entries require unique identity-derived IDs, bounded metadata, valid states, observations and leads; EXAMINED needs a read and DISCARDED needs a reason. Helper internals were not retrieved. [E1]
2. Advance rejects generation >= generationLimit-1. Site-option validation applies this guard and checks next-generation size, sources, follow-links and MaxCalls. Terminal-state and neighborhood-iteration guards remain unseen, so bypass or guaranteed prevention cannot be established. [E2,E5]
3. Feedback validates memory and advance first, accepts only PENDING/DISCARDED with a nonblank bounded reason for an existing target, changes state/reason, increments generation and reseals. Thus reopening an entry does not bypass the observed generation guard; actual resumed investigation is unverified. [E3]
4. JSON copying separates supplied memory. Feedback retains other fields, including read history, while replacing reason/state; no append-only feedback log is shown. Neighborhood admission copies/checks report integrity, validates original/replacement memory, disallows generation regression and requires all original identities, without proving every historical field unchanged. Initialization increments copied memory. Receipt-helper behavior and remaining admission logic are unknown. [E1,E3,E4,E7]
Stopped: retrieval calls exhausted; observations are static, with no experimental execution.

### Revisão dirigida — R01

4 chamadas adicionais; 7359 bytes novos. [Trechos e referências](runs/R01/delivered-evidence.json). [Resposta original](runs/R01/final.json).

1. Supplied memory is JSON-copied, bounded to 1 MiB/256 entries, schema/generation checked, and validated for identity-derived unique IDs, state-dependent integrity, observations/leads and canonical ID equality. Nil yields sealed empty memory; helper internals remain unseen. [E1]
2. Memory advancement rejects generation >= limit-1; site validation applies this guard, checks next-generation size, and bounds FollowLinks, sources and MaxCalls. Terminal-state and investigation-iteration guards are not established: neighborhood validation delegates to undelivered admission code. Therefore bypass/resumption cannot be concluded. [E2,E8,E9]
3. Feedback validates first, shares the generation guard, requires an existing target, permits only PENDING/DISCARDED and a nonblank bounded reason, increments generation and reseals within size bounds. PENDING is preferred during selection; known entries can still be fallback. This changes selection eligibility, not demonstrated authority to bypass investigation guards. [E3,E7]
4. Validation copies through JSON; feedback changes state/reason while retaining other entry fields, then sealing sorts entries and recalculates ID. Beginning uses validated memory and increments generation. Observation recording restores the old entry if capacity fails. Append-only history, caller preservation and actual runtime effects remain unverified. [E1,E3,E4,E5,E6]
Stopped: calls exhausted; missing admission/helpers require further evidence.

## C5

What makes neighborhood source origins and read receipts admissible, how do inconsistent receipts fail, and do accepted receipts establish authenticity or complete source coverage?

### Fluxo anterior — R08

4 chamadas adicionais; 7848 bytes novos. [Trechos e referências](runs/R08/delivered-evidence.json). [Resposta original](runs/R08/final.json).

1. Observed admission requires a validated memory entry with LastRead, valid identity/observation, unique entry, one validated documentation item, matching source/path/hash observation, and a collected bound receipt. GitHub bundles bind selected candidates by connector and owner/repository; followups bind EntryID to identity. [E1]
2. Receipt source, path, reference, byte count and ROOT_README_ONLY scope must correspond; bundle bytes equal content length. Items are capped at 32 KiB, origins at eight and aggregate content at 128 KiB. Primary collected receipts require matching outer/inner status, unique connector/candidate keys and exactly one corresponding bundle; bundle text is checked through a helper. [E1]
3. Inconsistencies return ErrIntegrity and admission propagates errors. Capacity overflow returns ErrInvalidRunInput, although the primary GitHub loop converts add errors to ErrIntegrity. Collected followups without bundles fail. ROOT_README_ONLY and bounded origins cannot establish complete repository coverage. [E1,E3]
4. Interpretation: these checks establish internal correspondence, not independently authenticated provenance or semantic confidence. Admission checks the report's computed ID, but no external authenticity proof is demonstrated. Helper implementations and remaining admission code are unseen; no experimental effects were verified. [E1,E3]
Stopped after four retrieval calls.

### Revisão dirigida — R09

2 chamadas adicionais; 5079 bytes novos. [Trechos e referências](runs/R09/delivered-evidence.json). [Resposta original](runs/R09/final.json).

1. Observed admission requires a valid memory identity, existing LastRead, unique memory-entry ID, one-item validated bundle, and matching valid source/path/hash observation. The item must be documentation, ≤32 KiB; bundle bytes must equal content length. GitHub bundles bind to selected candidates by repository identity; followups require COLLECTED and the derived entry ID. Helper definitions remain unseen. [E1]

2. Receipts must match COLLECTED status, source, path, byte count, reference ID and ROOT_README_ONLY scope. Collected primary receipts require matching outer/inner statuses, unique connector/candidate keys, and exactly one corresponding bundle. Bundle text is checked through an unseen helper. [E1]

3. Inconsistencies return ErrIntegrity; limits of eight origins/128 KiB return ErrInvalidRunInput inside add, although the GitHub loop converts add errors to ErrIntegrity. Collected followups without bundles fail; other bundleless followups are skipped. Validation forwards admission errors, but admission's implementation was not delivered. Root-README scope does not establish complete source coverage. [E1,E2]

4. Interpretation: these observed checks establish internal correspondence, not independently proven authenticity or semantic confidence. Hash/text helper guarantees, remote authentication and runtime effects remain unverified; no experiment was run. [E1]

Stopped: available evidence supports bounded conclusions; admission and helper semantics remain unresolved.

## C6

Does the in-memory VFS isolate stored data from caller mutation on write and read, what does listing expose, and which persistence or concurrency guarantees are actually visible?

### Fluxo anterior — R02

1 chamadas adicionais; 1302 bytes novos. [Trechos e referências](runs/R02/delivered-evidence.json). [Resposta original](runs/R02/final.json).

1. WriteFile locks exclusively, allocates and copies the input bytes, then assigns the buffer to the path. Repeated writes replace that entry and return nil. Subsequent caller mutation therefore does not change stored bytes; concurrent mutation of the input during copying is not protected by this mutex. [E1]

2. ReadFile holds a read lock and returns a fresh copy. Mutating the returned slice does not change storage. A missing path returns nil and a formatted error naming the path. [E1]

3. ListNodes returns one newly constructed DirectoryNode per stored path, with Path, Type="file", and byte-length Size. It exposes metadata, not stored byte slices or a constructed directory hierarchy. It iterates the map without sorting, so no stable ordering is established. Empty storage returns a nil slice. [E1]

4. The instance uses an RWMutex: writes exclude other operations, while reads and listings use shared locks. The visible implementation stores data only in its map and contains no disk persistence or recovery mechanism. Broader lifecycle/durability guarantees and behavior of external consumers are unexamined. These are code observations and interpretations; no runtime effects were experimentally verified. [E1]

Stopped: the complete implementation covers all four facets.

### Revisão dirigida — R07

1 chamadas adicionais; 1302 bytes novos. [Trechos e referências](runs/R07/delivered-evidence.json). [Resposta original](runs/R07/final.json).

1. WriteFile copies input into a fresh slice and assigns it under an exclusive lock. Later caller mutation cannot alter stored bytes; writing the same path replaces its value and returns nil. Concurrent input mutation during copying is not protected. [E1]
2. ReadFile holds a read lock and returns a fresh copy, isolating storage from subsequent caller mutation. A missing path returns nil and an error naming the path. [E1]
3. ListNodes constructs one DirectoryNode per stored path with Path, Type="file", and byte Size. It exposes metadata, without constructing directory hierarchy. Map iteration is unsorted; no stable ordering is promised. [E1]
4. The constructor creates an instance-local map. Writes use Lock; reads and listing use RLock throughout. This supports synchronized method access and coherent listing while writers are excluded. The implementation is memory-only, with no shown durability, recovery, or cross-instance sharing mechanism. No runtime or race tests were delivered: these are code-based interpretations, not experimentally verified effects. [E1]
Stop: all four local facets are supported; external guarantees remain unverified.

