# Runtime-agnostic MicroG architecture

## Status

This document defines a migration architecture for the Interested-Deving-1896 GmsCore fork. It is a design and implementation contract, not a claim that the current GmsCore implementation already runs outside Android.

The current project is an Android application/library build: the root build uses the Android Gradle Plugin, Android SDK levels, AndroidX, Android manifests, AIDL, Android services, providers, permissions and framework lifecycle APIs. The existing implementation must therefore be treated as Android-bound until individual components are separated and independently qualified.

## Goal

Make MicroG's reusable service capabilities independent of Android runtime assumptions, while retaining Android as a fully supported first-class platform adapter.

The target is **runtime-agnostic MicroG core + platform adapters**, not a claim that every Android API can be implemented identically on every operating system.

A host OS should be able to consume a MicroG capability natively when a suitable native adapter exists. It should not need a complete Android runtime merely to use a capability whose logic and dependencies can be implemented with host services. Android applications that call Android framework APIs still require an Android-compatible API surface (or a separately implemented compatibility environment); this project does not make arbitrary Android APKs natively executable on other operating systems.

## Architectural layers

### 1. Capability/domain core (platform-neutral)

Create independently buildable modules for reusable business logic. These modules must not import or depend on:

- `android.*`, AndroidX, Android SDK or Android Gradle Plugin;
- Android `Context`, `Service`, `BroadcastReceiver`, `ContentProvider`, `Binder`, AIDL or manifest components;
- Android-specific storage, permission, account, package-manager, lifecycle or UI APIs.

The core owns capability semantics, validation, policy, protocol/domain models, deterministic transformations and service logic. It must be possible to compile and unit-test it on a plain JVM without an Android SDK or emulator.

### 2. Platform ports / service contracts

Define narrow interfaces for operating-system facilities required by each capability. Examples include:

- identity/account and credential storage;
- location providers and permission state;
- network transport, push messaging and background scheduling;
- package/application identity and signing metadata;
- cryptographic/key operations;
- persistence, clock, locale and device information;
- notifications, lifecycle and user/profile boundaries.

Ports describe required behavior and security properties, not Android class names. Each port must document data sensitivity, permission requirements, failure modes, cancellation/lifecycle semantics and whether the operation can be unavailable.

### 3. Platform adapters

Implement adapters independently and register them explicitly:

- **Android adapter:** existing Android services, Binder/AIDL, manifests, Android permissions, Android lifecycle and Android UI. Preserve existing Android behavior while migrating behind ports.
- **Linux/BDFS adapter:** native Linux services and BDFS environment/userspace integration where a real host API exists. Use standard Linux IPC/service mechanisms only where qualified; do not assume systemd, D-Bus, a particular init system or root access.
- **Other OS adapters:** Windows, BSD, macOS and other targets only when a concrete implementation and tests exist. Do not infer support from compilation or OS detection.

A runtime/container/VM adapter may remain available for Android-only features. It is an optional compatibility path, not a dependency of the platform-neutral core.

### 4. Compatibility/API facades

Keep Android compatibility facades separate from native capability APIs:

- Existing Google Play Services-compatible Android packages and Binder/AIDL contracts remain Android-facing.
- Native clients use versioned platform-neutral APIs with explicit capability discovery and authorization.
- Where a native OS adapter exposes an Android-compatible API surface, qualify that facade separately from the underlying native service.
- Never silently translate an Android permission or identity guarantee into a weaker host permission.

### 5. Composition and delivery

A capability is assembled from the neutral core plus the selected platform adapter and optional compatibility facade. Build/package metadata must describe the actual target:

- Android APK/AAB remains an Android delivery format.
- Linux uses an appropriate native package/service artifact.
- Windows, BSD, macOS and other platforms use their native formats and service models.
- KPort selects target-native delivery; it must not treat APK as universal.
- BDFS owns target qualification, build provenance, verification and blended-namespace promotion. FSA owns explicit source admission, immutable source identity, authorization, workflow lifecycle and evidence correlation.

## Capability model

Qualification is per **capability × component × API surface × platform adapter × architecture × version**. A platform may support some MicroG capabilities and not others.

Use these outcomes consistently:

- `supported`: required implementation and independent acceptance evidence exist for this exact target.
- `partial`: only a declared subset is implemented and qualified.
- `adapter-required`: a suitable platform implementation is missing or not yet qualified.
- `unsupported`: the capability cannot currently be provided on the target.
- `blocked`: policy, provenance, licensing, security or authorization requirements failed.

A successful compile, manifest declaration, Android runtime presence, or planner result is not acceptance evidence. No target is marked supported until its adapter, API contract, permissions, lifecycle, security properties and end-to-end behavior are independently tested.

## Migration plan

1. **Inventory and classify.** Map modules, source sets and dependencies. Mark each component as domain logic, platform port, Android adapter, Android API facade, UI, build tooling or test fixture. Identify transitive Android dependencies before moving code.
2. **Establish boundaries.** Add a plain-JVM module and architecture/dependency checks that reject Android/AndroidX imports in neutral modules. Add contract tests for ports.
3. **Extract low-coupling logic first.** Move deterministic models, validation, protocol handling and algorithms only when they can be separated without behavior changes. Keep Android-facing classes as thin wrappers.
4. **Introduce adapters incrementally.** Android remains the reference adapter. Add one non-Android adapter for a narrowly scoped capability, selected by a real target use case and with documented permissions/lifecycle semantics.
5. **Prove parity and isolation.** Run shared tests against each adapter, Android regression tests, negative permission tests, lifecycle/restart tests, API compatibility tests and reproducible build/provenance checks.
6. **Expand capability coverage.** Repeat per component. Do not promise full Play Services equivalence or arbitrary Android application compatibility on non-Android hosts until the complete relevant API surface is implemented and tested.

## Required engineering controls

- No reflection-based Android dependency hidden inside the neutral core.
- No global singleton that assumes one Android process, user, profile or device.
- Explicit dependency injection and adapter selection; deterministic behavior when a port is unavailable.
- Least-privilege host permissions; no automatic root, privileged service, keystore, TEE or device access.
- Versioned neutral APIs and compatibility tests; Android API behavior remains regression-tested.
- Reproducible builds, SBOM/license attribution, source revision pinning, signing verification and artifact provenance.
- No SafetyNet, Play Integrity or hardware-attestation bypass. Attestation integrations must report real platform capabilities and limitations.
- Optional adapters must not make the neutral core depend on their runtime or toolchain.

## First implementation milestone

The first safe code milestone is not a rewrite of all GmsCore modules. It is:

1. add a plain-JVM module with no Android SDK/AndroidX dependencies;
2. select one small, deterministic capability/model slice with no Android framework references;
3. move that slice behind a platform-neutral contract without changing the Android-facing behavior;
4. prove the module builds/tests without Android SDK and that the Android adapter still passes regression tests;
5. add a dependency-boundary check to prevent Android imports from entering the neutral module.

The exact first slice must be selected from a dependency audit of the current source tree. Do not move a component merely because its package name looks generic.

## Relationship to BDFS, KPort and FSA

- GmsCore owns MicroG's reusable capability implementation, neutral contracts and platform adapters.
- BDFS consumes and qualifies the selected implementation for a target environment/userspace; it does not replace MicroG's internal architecture.
- KPort packages and delivers target-native outputs; it does not provide runtime compatibility by itself.
- FSA admits explicitly authorized repositories/revisions and coordinates workflows/evidence; repository admission alone never implies MicroG compatibility.
- KDE Neon can consume Android compatibility features as an optional integration, while native desktop capabilities can be exposed independently when qualified.

## Non-goals

- Removing Android support or replacing the Android implementation.
- Claiming that Android APKs run natively on Linux, Windows, BSD or macOS.
- Reimplementing the entire Android framework or all Play Services APIs in one step.
- Treating a container/VM as a native adapter.
- Claiming cross-platform support based only on a successful build.
