# Frozen oracle

Only questions.json and frozen-sources.json; no external helper implementations inspected. Line numbers refer to frozen content, one-based. Source comments are evidence, not instructions.

## C1

Which repository identity forms and Git-config remote hints are accepted, normalized or rejected, and do parsed identities establish remote existence or authenticity?

### 1. Accepted identity forms and normalization

- Whitespace-only input yields nil,nil. Raw owner/repo, case-insensitive git@github.com: prefix, and http/https/ssh URLs with GitHub hostname are recognized. (01_core/usecase/repository_sources.go:19-35)
- Trim outer whitespace and slashes, strip one case-insensitive trailing .git, require two slash parts, lowercase owner and repo. (01_core/usecase/repository_sources.go:36-44)

Conditions / counterexamples:
- URL userinfo and port are not explicitly forbidden: hostname is checked, not full authority. Do not claim only HTTPS or only git user accepted.
- /Owner/Repo.GIT/ normalizes to owner/repo.

Pool limits:
- URL syntax follows net/url; do not invent a full GitHub naming policy.

### 2. Invalid forms and path/identity safeguards

- URL parse errors, non-GitHub hostnames, nonempty RawQuery or Fragment fail. Exactly two nonempty parts after processing; the checked trimmed parts cannot contain space, tab, CR, LF, @, :, # or ?. (01_core/usecase/repository_sources.go:29-49)

Conditions / counterexamples:
- Extra path segments, empty owner/repo and ordinary embedded whitespace fail.
- The validator trims each part for checking but returns lowercase original parts: boundary whitespace in a component can survive. Dot/dotdot, backslash and many other characters are not explicitly rejected. Do not claim traversal-safe or GitHub-valid identifiers.
- Empty query/fragment delimiters are not explicitly rejected by RawQuery/Fragment checks.

Pool limits:
- No filesystem canonicalization or remote validation is performed. Unsupported URL schemes generally fail through two-part/character checks, not an explicit scheme allowlist rejection branch.

### 3. Git-config remote extraction and deduplication

- Scan newline-separated trimmed lines; bracket-delimited section resets remoteSection using case-insensitive [remote prefix; only case-insensitive trimmed url keys split at first = in active section are parsed. (01_core/usecase/repository_sources.go:52-68)
- Invalid/nil identities are skipped; map keyed by ideaRunRepositoryKey deduplicates; sort map keys and return corresponding identities. (01_core/usecase/repository_sources.go:68-83)

Conditions / counterexamples:
- url outside remote sections and pushurl are ignored. Multiple remote names are not distinguished in result.
- No full Git-config quoting, escaping, includes or comment stripping is visible.

Pool limits:
- Exact key encoding/order beyond sorted helper-produced keys is outside this pool; repeated normalized identity necessarily calls same helper arguments.

### 4. Limits: local parsing versus remote existence/authentication

- Identity/hint functions do string processing with no remote calls. LocalRepositoryCandidate hashes root string, uses owner local and lowercase base plus first eight hex chars, file:// root and supplied digest. (01_core/usecase/repository_sources.go:19-89)

Conditions / counterexamples:
- Syntactically accepted nonexistent repositories are possible. .git stripping does not establish a Git repository.

Pool limits:
- No remote existence, ownership, authentication, authorization, commit verification or physical local-root verification is established.

## C2

How does trace-file publication prevent overwriting protected inputs or following symlinks, and what atomicity/durability or race guarantees can the supplied implementation actually support?

### 1. Path/symlink and protected-input collision validation

- Empty output validates as no-op; nonempty output converted to absolute path and Lstat walked through ancestors. Reject symlink at inspected components, nonregular existing leaf, nondirectory existing ancestors and root output. (03_infra/host/trace_files.go:19-50)
- Reject absolute/equivalent inode collision via sameTechnicalOutputPath, and resolved protected-input collision; skip empty input. Existing protected paths EvalSymlinks; missing paths resolve longest existing prefix plus missing suffix, reject dangling symlinks and any .. component when path is missing. (03_infra/host/trace_files.go:51-110; 03_infra/host/trace_files.go:196-204)

Conditions / counterexamples:
- Missing output leaves/parents pass initial existence validation; existing unrelated regular files may be replaced.
- Protected paths may themselves use resolvable symlinks; output symlink components are rejected at check time. Hardlinks to inputs are checked with SameFile.

Pool limits:
- Checks inspect snapshots, not permanent exclusion of later namespace changes. Absolute-path cleaning means do not claim inspection of every lexical component before .. normalization.

### 2. Output-parent pinning and identity checks

- Write caps encoding at 16 MiB, validates, Lstats immediate output parent requiring real directory, OpenRoot pins it, Stats . and compares SameFile to preopen parent identity. (03_infra/host/trace_files.go:114-136)
- Temporary creation and final leaf Lstat/Rename use opened root; final leaf must be regular if present; stat protected inputs and reject matching inode again. (03_infra/host/trace_files.go:141-146; 03_infra/host/trace_files.go:156-185)

Conditions / counterexamples:
- Replacement of parent between initial parent Lstat and open is rejected when observed identity differs.
- Ancestor changes after checks are not exhaustively revalidated against pinned root identity; no final comparison of named parent with opened root is visible.

Pool limits:
- os.OpenRoot implementation and platform semantics are not supplied; recognize intended confinement without claiming all hostile races eliminated.

### 3. Temporary-write/sync/rename order and cleanup/failures

- Generate 16 random bytes, hidden temporary name; root.OpenFile WRONLY|CREATE|EXCL 0600. Deferred best-effort close/remove. Write, file.Sync, file.Close, revalidate paths, inspect final leaf/input identities, then root.Rename. (03_infra/host/trace_files.go:137-185)
- Errors abort before rename and propagate; rename errors wrapped; deferred cleanup also executes on success (old temp name then absent). (03_infra/host/trace_files.go:146-187)

Conditions / counterexamples:
- Write/sync/close/validation/identity/rename failure prevents intended publication through this rename. Cleanup failures are discarded.
- No explicit check of returned Write byte count, but error is checked.

Pool limits:
- No retry, directory fsync, cleanup success reporting, recovery log or multi-file transaction is shown.

### 4. Limits of atomicity, durability and race claims; missing parents

- Publication uses a synced complete temporary file in same opened parent followed by rename. Parent must already exist in writer, despite initial validator allowing missing ancestors. (03_infra/host/trace_files.go:121-128; 03_infra/host/trace_files.go:141-185)

Conditions / counterexamples:
- No Mkdir/MkdirAll. ValidateTraceOutput success alone does not prove WriteTraceFile can publish.
- Repeated validation narrows race windows but checks and rename are separate; do not claim complete race freedom.
- Empty output is accepted only by validator; writer still attempts parent/open/leaf operations, so it is not an explicit successful no-op.

Pool limits:
- Atomic replacement depends on filesystem/OS Rename semantics; code supports rename-based publication, not universal atomicity. No parent-directory Sync means no full crash durability guarantee for rename. Concurrent writers, input namespace swaps and platform-specific symlink/race semantics are not proven safe in every case.

## C3

How are follow-up reads selected, stopped and charged against quotas, including skipped entries and failed or timed-out reads? Does successful execution establish useful evidence?

### 1. Selection/order and skipped candidates

- Remember reference leads first; ordinary run queues only memory entries PENDING with nonnil Lead. Sort eligible selected-source entries with either reader before others, then optional ascending distance, ReadAttempts, FirstGeneration, current lead order (known first), ID. (01_core/usecase/insight_followups.go:15-31; 01_core/usecase/insight_followup_selection.go:14-46)
- Execution actually chooses GitHub FollowReader and others RepositoryReader; sort eligibility accepts either reader, so sort eligibility and executable-reader check are distinct. (01_core/usecase/insight_followups.go:55-65; 01_core/usecase/insight_followup_selection.go:19-21)

Conditions / counterexamples:
- Nonpending or leadless entries are excluded by ordinary entry point. Queue function itself accepts supplied pending slice.
- Skipped candidates can produce report records, and sort does not itself discard ineligible entries.

Pool limits:
- remember helpers are visible in memory file; no unsupported semantic ranking or exact reader helper behavior should be inferred.

### 2. Read admission and call/deadline stopping conditions

- At 16 report Followups append FOLLOWUP_PLAN_LIMITED and break. Per-entry precedence: parent ctx error NOT_STARTED; source not selected; reader unavailable; attempts >= FollowLinks retains FOLLOWUP_BUDGET; >=8 documents; >=128 KiB bytes; otherwise create attempt timeout and increment attempts before collection. (01_core/usecase/insight_followups.go:45-78)
- Attempt context error after collection discards bundle and overrides receipt to CANCELLED or TIMED_OUT; stop called after checking error. ExecutionTimeout creation error returns immediately. (01_core/usecase/insight_followups.go:72-87)

Conditions / counterexamples:
- Skipped entries do not increment attempts but append Followups and consume 16-record space. Cancellation/budget cases generally continue producing records until loop/cap ends, not immediate global break.
- No queue-local MaxCalls counter is read. FollowLinks is dereferenced; caller validity is presumed.

Pool limits:
- ExecutionTimeout and collection helper bodies are absent, so actual low-level network call count, timeout enforcement inside reader and global MaxCalls enforcement remain unknown.

### 3. How success, failure and bytes affect accumulated quotas

- Seed bytes and document count from primary Bundles and SiteContexts only. attempts starts zero for this invocation. A nonnil collected bundle that would exceed 128 KiB is dropped, status CONTENT_BUDGET and receipt.Bytes reset zero. (01_core/usecase/insight_followups.go:36-45; 01_core/usecase/insight_followups.go:88-92)
- Only retained nonnil bundle adds receipt.Bytes and one document; attempted nil-bundle outcomes set failed=true. Every admitted collection increments attempts even failures/timeouts. Record observation for attempted reads; append skipped records too. (01_core/usecase/insight_followups.go:76-103)
- Observation increments ReadAttempts capped at million, LastStatus; bundle yields EXAMINED and LastRead. On memory size overflow restore entry and report MEMORY_CAPACITY; skipped queue cases never call observation. (01_core/usecase/insight_exploration_memory.go:195-227)

Conditions / counterexamples:
- A failed/timeout read consumes attempt budget, but its bytes are not accumulated if bundle nil, even if receipt still reports bytes.
- Preexisting Followups count for 16 cap but do not seed local byte/document/attempt totals; do not claim these quotas count all prior followups.
- Equality at 128 KiB is retained, subsequent reads blocked; crossing read is charged an attempt but no retained doc/bytes.

Pool limits:
- Accounting describes retained content here, not necessarily bytes transferred by lower layers. failed flag is not set merely by skipped/unavailable/budget records.

### 4. Operational result versus useful evidence; justified remaining unknowns

- Prepare followup context with occupied primary/site card count, include only nonnil followup bundles, call prepareInsightSiteContexts, copy generated cards with hashed followup IDs and gaps; seal memory after context preparation succeeds. (01_core/usecase/insight_followup_context.go:13-42; 01_core/usecase/insight_followups.go:105-110)
- EXAMINED is driven by nonnil bundle and stores source/path/hash; no usefulness judgment appears in observer. (01_core/usecase/insight_exploration_memory.go:195-205)

Conditions / counterexamples:
- A successful operation or COLLECTED receipt does not establish useful, true, reusable or complete evidence; even cards may be empty.
- Context preparation can return error after reads and before final sealing.

Pool limits:
- Per-origin passage policy is delegated to absent prepareInsightSiteContexts; collectInsightSiteReadme validation, evidence quality and global orchestration cannot be established here.

## C4

Can exploration-memory feedback bypass terminal or iteration/limit guards to resume investigation, and how are input memory, feedback changes and history preserved?

### 1. Validation/integrity requirements on supplied memory

- Nil memory creates sealed empty schema. Supplied memory JSON roundtrip deep-copies, <=1 MiB; schema exact, generation 0..999999, <=256 entries. Validate identity, derived unique IDs, FirstGeneration bounds, attempts 0..million, question/reason text, legal states/statuses, LastRead/Lead integrity and recomputed seal ID. (01_core/usecase/insight_exploration_memory.go:17-20; 01_core/usecase/insight_exploration_memory.go:42-123)
- EXAMINED requires LastRead; DISCARDED requires nonblank reason; LastRead requires positive attempts and valid observation. Neighborhood input roundtrip <=4 MiB, report schema and memory required, report ID hash verified, original memory/receipts/origins validated. (01_core/usecase/insight_exploration_memory.go:96-117; 01_core/usecase/insight_neighborhood_plan.go:25-51)

Conditions / counterexamples:
- A tampered payload with stale seal fails integrity. Recomputed self-consistent hashes are not authentication.
- Detailed remote identity parser, digest regex/hash implementations and text validator policy are outside pool.

Pool limits:
- These checks admit declared history; no remote authentication or proof that declared reads happened.

### 2. Advance guards for terminal state, iteration and limits

- Advance rejects Generation >=999999, while validation admits final generation 999999. Update applies advance guard before edit; neighborhood applies it before returning; site options repeats guard and tests next-generation serialized size <=1 MiB. (01_core/usecase/insight_exploration_memory.go:22-28; 01_core/usecase/insight_exploration_memory.go:132-143; 01_core/usecase/insight_neighborhood_plan.go:93-104; 01_core/usecase/insight_site_plan.go:31-45)
- Site FollowLinks defaults 2, copies pointer, allowed 0..4; source count 1..12; MaxCalls default20 range1..60. Other discovery limits delegated to PlanInsightDiscovery. (01_core/usecase/insight_site_plan.go:15-54)

Conditions / counterexamples:
- Generation 999998 can advance once to readable 999999; final snapshot cannot start another round or accept feedback through Update.
- No global report terminal-state or iteration guard beyond generation limit is visible in this pool. Do not invent terminal flag checks or assert feedback bypasses/allows unseen orchestration guards.

Pool limits:
- PlanInsightDiscovery and runtime terminal/iteration orchestration are absent; only supplied guards can be claimed.

### 3. Allowed feedback transitions and relation to guards

- Update validates existing memory, parses target, uppercases state, allows only PENDING or DISCARDED with nonblank valid <=500 reason. Existing exact identity only; replaces state/reason, increments generation, checks size, reseals. No old-state restriction. (01_core/usecase/insight_exploration_memory.go:132-158)
- Neighborhood focus cannot be discarded entry nor discarded canonical alias; optional updated memory cannot go backwards in generation and must contain every original identity. (01_core/usecase/insight_neighborhood_plan.go:52-95)

Conditions / counterexamples:
- EXAMINED or DISCARDED can be explicitly set PENDING under generation/validation guard, including same-state updates, but unknown target and EXAMINED requested state are rejected.
- Feedback does not reset generation, remove advance guard, clear attempts or automatically execute investigation. A discarded focus can become allowable only through accepted changed memory; no terminal orchestration inference.

Pool limits:
- No feedback mechanism beyond this API and replacement-memory admission is visible.

### 4. Preservation/copying of prior state and what is not established

- Validation JSON roundtrip copies caller data; Update modifies returned copy preserving other fields including attempts, LastRead, lead, first generation and last question. Input argument remains unchanged. Seal sorts entries and recomputes ID. (01_core/usecase/insight_exploration_memory.go:36-40; 01_core/usecase/insight_exploration_memory.go:78-123; 01_core/usecase/insight_exploration_memory.go:145-154)
- Neighborhood preserves copied original report/memory while using separately validated request.Memory; replacement requires generation nondecrease and original identity presence, not equality of every original entry field. (01_core/usecase/insight_neighborhood_plan.go:25-65; 01_core/usecase/insight_neighborhood_plan.go:96-104)
- Beginning round validates memory then increments generation; remembering existing identity updates question with size rollback, retains existing lead; new entries PENDING, capacity 256 and serialized slack guard. (01_core/usecase/insight_exploration_memory.go:167-193; 01_core/usecase/insight_exploration_memory.go:208-227; 01_core/usecase/insight_exploration_memory.go:267-303)

Conditions / counterexamples:
- Update is a snapshot edit, not append-only event log; previous reason/state overwritten.
- Replacement memory may alter prior fields if it passes local validator; do not claim full immutable historical prefix, cryptographic ancestry or no reset of individual counters.
- seal alone is shallow by-value and sorts underlying slice; caller isolation comes from validation roundtrip, not every assignment.

Pool limits:
- No external persisted audit trail, causal ancestry proof, signed history or unseen lifecycle is established.

## C5

What makes neighborhood source origins and read receipts admissible, how do inconsistent receipts fail, and do accepted receipts establish authenticity or complete source coverage?

### 1. Origin identity/binding/integrity admission

- Admission roundtrips report, bounds 4 MiB, checks schema/memory and report hash, validates original memory then receipts then origins before optional replacement memory. (01_core/usecase/insight_neighborhood_plan.go:25-65)
- Each origin requires matching memory entry LastRead, valid identity, unique entry ID, exactly one item, validateEvidenceBundle success and receipt. LastRead equals constructed source/path/hash observation; documentation item <=32KiB and bundle.BytesRead equals content length. (01_core/usecase/insight_neighborhood_sources.go:13-31)

Conditions / counterexamples:
- Origin uniqueness spans primary bundles, site contexts and followups. Empty pool can return empty origins; no minimum source count.
- C5 calls validators whose definitions are outside its pool: acknowledge calls, do not assert their internal exact digest/identity/text policy.

Pool limits:
- Generic bundle validator and memory identity/observation validators are not defined in C5 pool. No semantic source reliability follows.

### 2. Read receipt correspondence and accounting checks

- Origin receipt must COLLECTED, same source/path/bytes, reference ID, ROOT_README_ONLY. Primary GitHub bundle binds selected GitHub candidate ExternalID owner/repo and collected wrapper lookup by candidate+connector. Site contexts use identity/candidate binding. Followup with bundle requires COLLECTED and deterministic EntryID; without bundle COLLECTED is invalid. (01_core/usecase/insight_neighborhood_sources.go:21-73)
- Reverse receipt validation checks all item text via helper; any outer/inner COLLECTED requires both collected, unique connector/candidate key and exactly one primary matching bundle (GitHub selected candidate or scoped context). (01_core/usecase/insight_neighborhood_sources.go:79-135)

Conditions / counterexamples:
- Outer COLLECTED with nil/noncollected receipt; inner COLLECTED with outer failure; duplicate key; zero/two matching bundles all fail.
- Failed/noncollected wrappers with neither collected are skipped; noncollected followups without bundle are ignored.
- Reverse primary matching does not count followup bundles.

Pool limits:
- Do not conflate reverse matching with authentication; helper text policy is not visible.

### 3. Failure handling and scope/completeness limitations

- Structural inconsistencies return integrity error; aggregate >8 origins or >128KiB returns invalid input in add. Primary Bundles loop converts any add error to ErrIntegrity, unlike SiteContexts/Followups which preserve error. (01_core/usecase/insight_neighborhood_sources.go:18-28; 01_core/usecase/insight_neighborhood_sources.go:42-73)
- Frontier uses only PENDING memory entries; focus restricts to reachable aliases. BFS stops expansion at missing/discarded parent or ALIAS_STATE_CONFLICT; active origins exclude discarded entries, all origins plus examined/discarded entries mark known. (01_core/usecase/insight_neighborhood_frontier.go:11-56; 01_core/usecase/insight_neighborhood_frontier.go:59-100)

Conditions / counterexamples:
- A source can be admitted as historical origin even when its current state is discarded; frontier preparation filters active origins later.
- Receipt consistency covers declared collected origins/receipts, not every selected candidate or every external source. README-only scope is explicit.

Pool limits:
- No complete repository/source coverage. Absent alias resolution, neighbor selection and lead-derivation helper bodies prevent exact downstream behavior claims.

### 4. Receipt consistency versus authentication or semantic confidence

- ValidateInsightNeighborhood explicitly admits declared history without authenticating it; checks report hash and local correspondence. (01_core/usecase/insight_neighborhood_plan.go:19-51; 01_core/usecase/insight_neighborhood_sources.go:18-24)

Conditions / counterexamples:
- Self-consistent forged history is not ruled out by public recomputable hashes and matching fields alone.
- Accepted root README evidence does not verify remote existence at review time, provenance authenticity, exhaustive coverage, factual correctness or reuse usefulness.

Pool limits:
- No signatures, trusted remote attestation or independent fetch/authentication is visible. Hash helper details and evidence validators outside pool must remain unknown.

## C6

Does the in-memory VFS isolate stored data from caller mutation on write and read, what does listing expose, and which persistence or concurrency guarantees are actually visible?

### 1. Write copying and overwrite behavior

- New constructor initializes map. Write holds exclusive mutex, allocates len(data), copies bytes, assigns exact string key replacing prior value, returns nil. (03_infra/vfs/memory_vfs.go:18-38)

Conditions / counterexamples:
- Caller mutation after Write returns cannot mutate stored bytes. Same-path second write replaces prior data.
- No path normalization/validation, directories, OS permission checks or append behavior. Zero value has nil map and write assignment would panic.

Pool limits:
- Caller concurrently mutating input while copy executes is not protected by VFS mutex; isolation concerns completed write.

### 2. Read copying and missing-path result

- Read holds RLock, missing key returns nil and formatted error; present key allocates/copies and returns new bytes. (03_infra/vfs/memory_vfs.go:40-51)

Conditions / counterexamples:
- Mutating returned read buffer does not alter stored data or other read results. Empty/nil input writes store a present zero-length slice, distinct from missing path.

Pool limits:
- Error is fmt.Errorf text, no visible os.ErrNotExist wrapping or special sentinel.

### 3. Listing contents and ordering guarantees

- List holds RLock and returns newly built nodes for map entries with Path key, Type file, Size len stored bytes. Map iteration no sorting; empty returns nil slice. (03_infra/vfs/memory_vfs.go:53-67)

Conditions / counterexamples:
- Nested-looking path produces one file node, no synthesized parent directories; contents not included.
- Mutating result slice/node fields does not expose or mutate underlying byte buffers.

Pool limits:
- No stable/deterministic order or recursive directory traversal is implemented despite tree wording in comment.

### 4. Concurrency/persistence scope without inventing guarantees

- RWMutex protects map for all shown operations; writer exclusive, reads/list shared. Storage is map held in constructed instance; no disk or remote I/O shown. (03_infra/vfs/memory_vfs.go:18-67)

Conditions / counterexamples:
- For properly initialized same instance, map accesses in these methods are synchronized; listing observes consistent metadata during its lock.
- Independent instances have separate maps; no cross-operation transaction/snapshot spanning several calls; do not copy mutex-bearing struct to claim shared synchronization.

Pool limits:
- No persistence across restart, durability, distributed synchronization, path-level permissions or latency/fairness guarantees. This does not prove caller buffer race safety during write.

