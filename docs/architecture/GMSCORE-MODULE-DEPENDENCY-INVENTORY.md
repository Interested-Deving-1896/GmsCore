# GmsCore source and build dependency inventory

## Audit status

This is a source-level baseline for the runtime/build/compiler agnosticism migration. It is based on the repository's `master` tree inspected on 2026-12-02. It is not a full transitive dependency graph, and it does not authorize a source move or claim any non-Android target is supported.

## Findings

### Root build and settings

- `settings.gradle` declares a large multi-project build: the primary `play-services-core` application, dozens of Play Services compatibility modules, Firebase modules, Kotlin extensions, and dedicated `core` subprojects.
- Optional modules are selected using `local.properties` flags, including Huawei and Nearby-related modules. A portable build must make feature selection explicit and reproducible rather than depend on an untracked developer-local file.
- Root `build.gradle` pins Android Gradle Plugin 8.2.2, Kotlin Gradle Plugin 1.9.22 and Square Wire 4.9.9, and defines Android SDK/build-tools levels. These are root build orchestration inputs, not proof that each child module needs the Android runtime.
- Root build versioning invokes Git commands (`git describe`, `git rev-list`, `git show-ref`, `git status`) unless `GRADLE_MICROG_VERSION_WITHOUT_GIT=1`. This is a build-host/reproducibility concern that must be isolated or represented explicitly in build provenance.
- Root build dependencies and repositories are configured centrally; module-level dependency declarations must be audited before extracting any module.

### Representative modules inspected

| Module | Build configuration observed | Initial classification |
|---|---|---|
| `play-services-core` | Android application + Kotlin Android; AndroidX, Compose, Android lifecycle/work APIs, Android manifest/flavors, Android SDK/NDK ABI filters; aggregates many compatibility modules | Android application / compatibility facade; not a portable-core candidate |
| `play-services-tasks` | Android library plugin, Android SDK config and publication/signing scripts; depends on `play-services-basement` | Android-facing library; requires source and transitive dependency audit |
| `play-services-core-proto` | Kotlin/JVM plugin + Square Wire code generation/runtime and gRPC client; Java/Kotlin target JVM 8; generated source under Gradle build directory | Potential protocol/model boundary candidate for further audit, but not runtime-agnostic and not yet selected for extraction |

### Immediate implications

1. The current top-level build is Android/Gradle-centric. Runtime independence cannot be achieved by changing KPort package metadata alone.
2. `play-services-core` is deeply coupled to Android application facilities and should remain an Android adapter/application target during early migration.
3. `play-services-core-proto` is the most promising of the three inspected modules for a follow-up boundary audit because its module build file does not apply the Android Gradle Plugin. However, it still uses Kotlin/JVM, Wire code generation, Gradle, and JVM-targeted outputs. It is therefore only a candidate for protocol contract extraction, not a demonstrated portable implementation.
4. `play-services-tasks` cannot be treated as portable based on its API name; its build is explicitly Android-library based and it depends on another module that must be inspected.
5. Build-system independence requires an independent frontend consuming the same pinned inputs. A Gradle task that shells out to another tool is not sufficient evidence.
6. Compiler independence requires a second conforming compiler lane for the selected language/toolchain, where technically applicable. The inspected Kotlin/JVM module has no such evidence yet.
7. Build-host independence needs explicit treatment of Git metadata, local properties, environment variables, generated sources, dependency repositories and signing inputs.

## Required next audit before source extraction

- Enumerate all source files and imports for the proposed protocol/model slice.
- Trace its full compile/runtime dependency closure, including generated code and compiler plugins.
- Identify any Android types, AndroidX APIs, Android lifecycle assumptions, global process state, reflection, platform crypto, filesystem or networking assumptions.
- Document wire/protobuf schema ownership, compatibility policy and generated-binding reproducibility.
- Select a minimal contract/model slice only after the above evidence exists.
- Prove Android regression compatibility before and after extraction.
- Add a second build frontend and independent compiler lane only when the selected language ecosystem supports a genuine equivalent build.
- Keep all non-Android targets at `adapter-required` or `unsupported` until native adapters and end-to-end acceptance evidence exist.

## Explicit non-claims

This inventory does not claim a module has been extracted, that any non-Android adapter exists, that an alternate compiler or build frontend has passed, or that MicroG has been built, signed, published, installed or runtime-tested on Linux/BDFS, Windows, BSD or macOS.


## Follow-up protocol-source audit (2026-12-02)

The repository tree contains a dedicated `play-services-core-proto/src/main/proto/` source set with 24 checked-in Protocol Buffers definitions (including the CryptAuth and location-sharing subdirectories). The module build applies the Kotlin/JVM and Square Wire plugins, generates Kotlin bindings under the Gradle build directory, and declares both `wire-runtime` and `wire-grpc-client`.

This yields a useful but deliberately narrow distinction:

- The checked-in `.proto` files are language-neutral interface-definition inputs and are a stronger candidate for an authoritative cross-language contract than generated Kotlin classes.
- The current implementation/build of the module is still tied to Gradle, Kotlin/JVM, Square Wire code generation/runtime and JVM 8 outputs.
- The module is not itself an operating-system service, and the protocol definitions do not prove that any MicroG capability has a native non-Android implementation.
- The schema set includes service-specific protocol models; it must not automatically be relabelled as a stable public MicroG-native API. Compatibility, ownership, licensing/provenance and intended consumers need to be documented per schema before exposing it externally.

### Safe next step

Treat the checked-in Protocol Buffers definitions as a candidate source contract, not as an extracted portable core. Before moving or changing them:

1. enumerate every `import`, package, service and custom option across all 24 definitions;
2. build the complete schema import/dependency graph and verify all imported sources are present and correctly licensed;
3. pin the Protocol Buffers language/edition and define compatibility rules for field numbers, reserved identifiers, unknown fields and service evolution;
4. generate at least two independently consumed language bindings from the same pinned schema inputs, with reproducibility checks;
5. compare generated outputs and wire-level conformance vectors across implementations;
6. prove an independent build frontend can consume the same schema inputs without requiring the root Android Gradle build;
7. keep generated bindings as derived artifacts and preserve existing Android behavior through regression tests.

No source extraction, schema rewrite, new public API promise, or second compiler/build frontend is claimed by this audit. This is the narrowest evidenced path toward language/build-system independence without prematurely moving Android-bound implementation code.

## Bounded source/import audit results (2026-12-02, commit bbe7dd6967557119e874554e3bdc6cf95e4f7a1b)

The recursive Git tree at the audited commit contains **24** .proto files, not 23. The earlier count in this document was incorrect and is corrected above. The audit is now bounded to the complete checked-in proto source set; it is not being repeated as a generic audit-in-progress.

### Exact local import graph

All import statements found in the 24 files resolve to files inside this same source set. No unresolved or external .proto import was found.

| Importing schema | Local imports |
|---|---|
| checkin.proto | deviceconfig.proto |
| uploaddeviceconfig.proto | deviceconfig.proto |
| cryptauth/cryptauth_devicesync.proto | cryptauth/cryptauth_common.proto, cryptauth/cryptauth_directive.proto |
| cryptauth/cryptauth_directive.proto | cryptauth/cryptauth_common.proto |
| cryptauth/cryptauth_enrollment.proto | cryptauth/cryptauth_common.proto, cryptauth/cryptauth_directive.proto |

The remaining 19 schemas have no import statements. The graph has three clusters: check-in/device-config, upload-device-config/device-config, and CryptAuth common/directive/device-sync/enrollment. The CryptAuth imports are acyclic.

### Contract shape and portability findings

- Message-only schemas and RPC service declarations coexist. Services are present in apitoken.proto, familymanagement.proto, games.proto, gnots.proto, locationsharingreporter/user_location_frontend_service.proto, registration.proto, and snapshot.proto. This is a protocol inventory, not one coherent public MicroG API.
- The schemas do not all declare an explicit syntax or edition. The inspected set includes proto2 and proto3; omitted syntax declarations must retain the Protocol Buffers default and must not be silently normalized. No explicit edition declaration was found.
- Legacy Java generation options occur in the source set (for example java_package and java_outer_classname). These may be retained for Android compatibility, but must not define the only canonical package layout or generated language binding.
- play-services-core-proto/build.gradle applies Square Wire and Kotlin/JVM, declares wire-runtime and wire-grpc-client, and targets JVM 8 for Java/Kotlin compilation. Generated sources live under Gradle's build directory. This is a concrete Kotlin/JVM/Wire dependency boundary, not a runtime-neutral build.
- Licensing cannot safely be reduced to the root project license: the module build file carries Apache-2.0 SPDX metadata, while at least one CryptAuth schema explicitly carries Chromium Authors / BSD-3-Clause SPDX metadata. A per-file SPDX and upstream-provenance inventory is required before relocating or republishing the schema set. The root Apache-2.0 LICENSE does not override file-level notices.
- Several schemas describe Google-internal or service-specific protocol namespaces. Their presence in this fork does not establish ownership, permission to promise a stable public API, service availability, or suitability as a native host service.

### Decision and next implementation boundary

Do not extract all 24 schemas as a single MicroG core. Preserve them in place for now and treat them as a legacy protocol compatibility corpus. The safe first implementation slice is a separately versioned, language-neutral contract package that references only the schemas needed by one capability, with its import closure, file-level license/provenance, compatibility policy and data classification recorded in a manifest. Keep Android's current Wire-generated bindings intact while a second independent consumer is proven against the same schema inputs.

The next engineering task is not another source scan: add a machine-validated schema manifest and CI check that (1) enumerates the exact 24 files, (2) verifies every local import resolves, (3) records syntax/edition, package, service and per-file SPDX/provenance, and (4) fails on unreviewed schema changes. Then select one capability-specific contract slice and generate a second language binding with cross-language wire conformance tests. This establishes a repeatable boundary without falsely claiming runtime independence.