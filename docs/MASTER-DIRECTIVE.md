> Current Simulator interface policy (2026-12-04): the installed native radio
> product has only its display, power/restart and virtual USB surface. Application
> simulation, ARM Linux labs, fixtures and qualification dashboards are internal
> engineering tools, never fallback consumer modes. A missing lawful operating
> environment leaves a blank display and truthful error. QNX, factory execution,
> native SyncScan and host acceptance are separate gates.

> Current development constraint (2026-12-04): additional tooling budget is $0.
> No QNX account registration, vendor correspondence, SDK purchase or commercial
> development agreement is an active requirement. Use freely available, lawfully
> usable community resources and existing authorized software. Historical vendor
> acquisition instructions are superseded. Public SDK availability is not a
> license; no proprietary component or off-device execution right is inferred.

# SyncScan — Master Development Directive

## 1. Project mission

Develop SyncScan, an independent, native Ford SYNC 3 vehicle diagnostic, configuration, service and instrumentation platform intended to achieve comprehensive functional parity with FORScan wherever technically feasible.

SyncScan must provide a significantly more intuitive user experience than traditional automotive diagnostic software, designed specifically for the factory eight-inch SYNC 3 touchscreen.

This is a long-term, production-quality engineering project. Do not treat it as a proof of concept, disposable prototype, collection of scripts or single-vehicle application.

The existing SyncScan Git repository is the canonical project workspace.

## 2. Owner environment

The development and initial validation environment consists of:

- Apple MacBook Pro M2 with 24 GB unified memory.
- Apple Silicon macOS.
- Jailbroken Ford SYNC 3 with an eight-inch touchscreen.
- 2016 Ford F-150 as the primary reference vehicle.
- 2017 Ford Explorer Sport as a secondary reference vehicle.
- Original OBDLink MX Bluetooth adapter — explicitly NOT the MX+.
- iPhone with Personal Hotspot capabilities.
- Existing FORScan access on Windows for independent comparison and validation.

Do not assume the exact SYNC firmware version, QNX version, APIM hardware revision, available libraries or vehicle network topology. Discover and verify them.

The reference vehicles are initial validation targets, not restrictions on the platform's supported vehicles.

## 3. Development operating instructions

Take ownership of the complete development lifecycle, including research, architecture, implementation, testing, simulation, documentation, packaging and release preparation.

Work autonomously through all independently achievable milestones.

Do not stop merely because:

- A development milestone has been completed.
- An initial implementation is working.
- One research avenue is unavailable.
- An optional dependency cannot be obtained.
- A preferred implementation approach proves impractical.
- Physical hardware testing is temporarily unavailable while other productive work remains.

When encountering a blocker, investigate alternatives, document the limitation and continue with independent development activities.

Request Owner intervention only when physical hardware access, unavailable information, licensing, explicit authorization or another genuine external dependency requires it.

Do not fabricate hardware test results, protocol support, vehicle compatibility or feature completion.

Maintain a durable development state within the repository so that another Codex session can resume development without relying on conversation history.

Use efficient implementations appropriate for embedded automotive hardware. Minimize CPU usage, memory consumption, storage requirements, startup latency and unnecessary dependencies.

## 4. Phase 1 — USB-based system and vehicle discovery

Make the first physical deliverable a self-contained USB discovery package compatible with the installed SYNC 3 jailbreak and homebrew execution mechanism.

Research and verify the applicable FMods Installer conventions before creating the package.

The intended user experience is:

1. Codex creates the discovery package.
2. The Owner copies it to a USB drive.
3. The Owner inserts the USB drive into the vehicle.
4. The SYNC 3 system executes the discovery utility.
5. The utility exports its results to the USB drive.
6. The Owner returns the USB drive to the Mac.
7. Codex automatically ingests and analyzes the resulting information.

The discovery package must collect all relevant, lawfully accessible, non-sensitive technical information required to develop SyncScan.

Investigate and inventory:

- QNX version, build, processor architecture and operating environment.
- APIM hardware and firmware identifiers.
- Available CPU, memory and storage resources.
- Filesystem organization and mount points.
- Available executables, development libraries and shared libraries.
- Graphics frameworks, rendering capabilities and touchscreen interfaces.
- Application startup and integration mechanisms.
- CIP and VIP communication architecture.
- Interprocess communication interfaces.
- CAN drivers and exposed vehicle communication interfaces.
- Bluetooth hardware, drivers, services and supported profiles.
- Bluetooth Classic, SPP and RFCOMM capabilities.
- Wi-Fi connectivity and internet access.
- DNS, HTTP, HTTPS and TLS capabilities.
- USB capabilities.
- Existing diagnostic services and documented interfaces.
- Available recovery mechanisms.
- Existing homebrew application infrastructure.

Do not collect phone contacts, private messages, call history, navigation history, authentication credentials or unrelated personal information.

### Vehicle communication qualification

Investigate all applicable vehicle communication protocols and network paths, including:

- HS-CAN1.
- HS-CAN2.
- HS-CAN3.
- MS-CAN.
- ISO 15765-4.
- ISO-TP.
- UDS.
- Applicable Ford-specific diagnostic protocols.
- Gateway-routed diagnostics.
- Additional legacy protocols where supported by the adapter and vehicle.

Distinguish between:

- Physical network connectivity.
- Passive message reception.
- Diagnostic request capability.
- Diagnostic response capability.
- Gateway routing.
- Module accessibility.
- Configuration read capability.
- Configuration write capability established through later authorized validation.
- Service procedure availability.

Do not mistake passive CAN reception for unrestricted bidirectional diagnostic access.

Discovery must default to passive observation and explicitly allowlisted, bounded, non-mutating diagnostic requests. Do not brute-force module addresses, security access, diagnostic routines or arbitrary CAN messages on an operational vehicle.

### Original OBDLink MX qualification

Investigate whether SYNC 3 can communicate directly with the original OBDLink MX Bluetooth adapter.

Do not substitute MX+ documentation or assume the two products have identical capabilities.

Determine whether the installed Bluetooth stack provides:

- Device discovery.
- Pairing.
- Bluetooth Classic connectivity.
- SPP client functionality.
- RFCOMM connections.
- Bidirectional serial communication.
- Adapter identification.
- ELM/STN command compatibility.
- Supported network selection.
- Validated read-only vehicle diagnostics.
- Reliable connection recovery.
- Concurrent operation with normal iPhone connectivity where feasible.

Evaluate native APIM diagnostic communication and OBDLink-based diagnostic communication independently.

Prefer native APIM communication if it provides sufficient validated functionality. Otherwise, implement the OBDLink MX as an alternative transport.

Design the platform to support both methods without requiring changes to the user interface or diagnostic engine.

### Discovery output

Create a versioned, machine-readable discovery package containing:

- System inventory.
- Hardware inventory.
- Network topology.
- Available interfaces.
- Bluetooth capability report.
- Diagnostic capability matrix.
- Module inventory where safely obtainable.
- Protocol qualification results.
- Relevant logs.
- Error and limitation reports.
- Structured manifests and integrity checks.

Create a macOS-side discovery ingestion utility that validates the resulting data and converts it into actionable development inputs.

The discovery package must not flash firmware, modify As-Built data, invoke state-changing service routines, install persistent services or perform destructive operations.

## 5. Phase 2 — SYNC 3 emulator and development environment

Develop the most accurate practical software reproduction of the discovered SYNC 3 environment.

Pursue three complementary environments.

### Environment A: Application and vehicle simulator

Build a macOS-hosted simulator that reproduces:

- The eight-inch SYNC 3 display resolution and layout.
- Touchscreen interaction.
- Vehicle operating states.
- CAN network topology.
- Vehicle modules.
- Diagnostic responses.
- Configuration data.
- Live sensor data.
- Supported service procedures.
- Communication failures.
- Interrupted transactions.
- Adapter disconnects.
- Ignition transitions.
- Low-voltage conditions.

Support deterministic replay of recorded and sanitized vehicle communication data.

The simulator must support automated regression testing and development without requiring physical access to the vehicle.

### Environment B: Matching QNX runtime

Investigate the feasibility of running the discovered QNX version and architecture in a virtualized or emulated environment on Apple Silicon.

Research suitable QEMU targets, compatible toolchains, lawful runtime acquisition, binary compatibility and necessary hardware abstractions.

Attempt to execute actual SyncScan target binaries within the closest available compatible QNX environment.

Do not assume that matching the QNX version reproduces the APIM hardware.

Do not redistribute proprietary operating system images, Ford firmware or other software without appropriate authorization.

### Environment C: Full APIM emulation

Investigate full or partial emulation of the discovered APIM hardware, including relevant:

- Processor architecture.
- Memory layout.
- Storage interfaces.
- Graphics hardware.
- CAN interfaces.
- Bluetooth interfaces.
- CIP/VIP communication.
- Required peripherals and firmware dependencies.

Implement emulated hardware components where practical and legally permissible.

Document unsupported hardware dependencies and fidelity limitations.

Do not allow unsuccessful full-system emulation to block development against the application simulator or compatible runtime.

If exact hardware emulation is impractical, establish a hardware-in-the-loop testing strategy and identify any optional bench-testing equipment that would materially improve validation.

## 6. Phase 3 — Core platform architecture

Design SyncScan as a modular, extensible platform.

Establish independently testable components for:

- Vehicle identification.
- Vehicle profiles.
- Diagnostic transports.
- CAN communication.
- Diagnostic protocol handling.
- Module discovery.
- Diagnostic trouble codes.
- Live data and PID definitions.
- Configuration definitions.
- As-Built parsing.
- Configuration transactions.
- Factory service procedures.
- Capability discovery.
- Internet connectivity.
- Factory configuration retrieval.
- Local storage.
- Simulation.
- Data recording and replay.
- User interface.
- Safety enforcement.
- Installation and recovery.

Use portable native code for shared functionality wherever practical.

Select the actual language, compiler, UI framework and runtime dependencies based on the discovered SYNC environment rather than imposing incompatible modern frameworks.

Keep the diagnostic engine independent of the user interface.

Support interchangeable transports for native SYNC communication, the original OBDLink MX and simulated vehicles.

Make vehicle-specific information data-driven and extensible. Adding support for another Ford model should primarily involve validated vehicle and module definitions rather than rewriting the diagnostic engine.

## 7. Phase 4 — Native touchscreen user interface

Create an exceptionally intuitive, responsive user interface optimized for the factory eight-inch SYNC 3 touchscreen.

The application should visually integrate with SYNC 3 and feel like a factory-installed application.

The primary navigation must contain:

1. Home.
2. Configuration.
3. Services.
4. Diagnostics.
5. Gauges.

Provide secondary settings, application information, connection management and backup management without overcrowding the primary navigation.

### General user experience requirements

- Large touchscreen targets.
- Clear typography.
- Minimal navigation depth.
- Responsive interactions.
- Day and night themes.
- Factory-style presentation.
- Meaningful progress indicators.
- Clear error messages and recovery guidance.
- Plain-English terminology by default.
- Advanced technical information when requested.
- Searchable features and procedures.
- Favorites and frequently used functions.
- Vehicle-aware menus.
- Clear identification of unavailable or unvalidated functionality.
- No unnecessary confirmation dialogs for ordinary navigation.
- Appropriate confirmations for consequential vehicle changes.

Do not present unsupported functionality as operational.

The interface must distinguish simulated, disconnected, read-only and fully qualified vehicle connections.

## 8. Home menu

Provide a vehicle overview containing:

- Vehicle identity.
- Connection status.
- Active diagnostic transport.
- Ignition status where available.
- Battery voltage.
- Module availability.
- Diagnostic trouble code summary.
- Recent service history.
- Configuration differences.
- Recently used features.
- Favorite gauges.
- Quick access to the four primary functional menus.

Avoid clutter and unnecessary information.

## 9. Configuration menu

Develop a comprehensive module configuration interface targeting FORScan configuration capabilities.

Support, where validated:

- Automatic module discovery.
- Current configuration retrieval.
- Raw As-Built data.
- Human-readable configuration definitions.
- Factory configuration retrieval.
- Module-by-module comparison.
- Feature-by-feature comparison.
- Searchable configuration options.
- Boolean switches.
- Enumerated settings.
- Numeric settings.
- Configuration dependencies.
- Configuration backups.
- Selective restoration.
- Historical configuration snapshots.
- Configuration import and export.
- Advanced hexadecimal editing with appropriate safeguards.
- Transaction logging and read-back verification.

The default interface should allow users to change recognized factory features without needing to understand hexadecimal values.

Organize configuration both by vehicle module and functional category, including lighting, comfort, infotainment, instrumentation, convenience and other applicable vehicle features.

### Factory As-Built integration

Enable SyncScan to retrieve available original factory As-Built information using the vehicle VIN and the iPhone's Wi-Fi Personal Hotspot.

Investigate Ford and Motorcraft's official data retrieval mechanisms.

Implement lawful, supported retrieval methods without bypassing access controls, authentication requirements or service restrictions.

Qualify:

- Hotspot connectivity.
- DNS resolution.
- HTTPS compatibility.
- TLS certificate validation.
- Factory As-Built availability.
- Download integrity.
- VIN association.
- Parsing and caching.
- Offline access to previously downloaded information.

If direct retrieval from SYNC is not technically possible, implement an alternative such as a Mac-assisted download and USB import.

Do not disable TLS certificate validation to accommodate an outdated operating system.

Provide an intuitive comparison interface showing:

- Factory value.
- Current value.
- Recognized feature description.
- Affected module.
- Whether a difference exists.
- Available restoration options.
- Compatibility and confidence information.

Support selective restoration of validated configuration changes previously made with FORScan.

Recognize that differences from factory configuration can result from replacement modules, retrofits, firmware updates or legitimate service activities.

Never assume that restoring an entire factory configuration is appropriate merely because differences exist.

## 10. Services menu

Develop an extensible factory service procedure framework targeting the breadth of FORScan service functionality.

The framework must support structured procedure definitions containing:

- Applicable vehicles.
- Applicable modules.
- Supported firmware revisions.
- Required equipment.
- Required ignition state.
- Required operating conditions.
- Safety prerequisites.
- User instructions.
- Progress reporting.
- Expected responses.
- Completion verification.
- Failure handling.
- Recovery guidance.
- Validation evidence.

Potential supported categories include:

- Battery management.
- Maintenance resets.
- Powertrain service procedures.
- Transmission service procedures.
- Module initialization.
- Sensor calibration.
- Manufacturer-supported relearn procedures.
- Body electronics.
- Climate control.
- Other documented Ford factory service functions.

Research additional FORScan service categories and maintain a comprehensive feature inventory.

Implement service procedures only when the underlying operation, applicability, prerequisites and failure behavior are sufficiently documented and validated.

Do not infer executable procedures from service names.

Safety-critical procedures must remain unavailable for live execution until appropriately qualified using documented procedures and suitable testing environments.

Do not implement immobilizer bypasses, unauthorized security access, emissions defeat, safety-system defeat or undocumented security circumvention.

Firmware programming must be treated as a separate, explicitly qualified capability requiring compatible hardware, stable power, recovery mechanisms and an appropriate wired interface. Do not perform firmware programming using the original Bluetooth MX.

## 11. Diagnostics menu

Target comprehensive Ford diagnostic functionality.

Implement an extensible diagnostic framework supporting:

- Full vehicle scans.
- Individual module scans.
- Module identification.
- Module part numbers.
- Firmware and calibration identification.
- Current diagnostic trouble codes.
- Historical and pending diagnostic trouble codes.
- Manufacturer-specific fault code definitions.
- Freeze-frame data.
- Live PID data.
- Supported module self-tests.
- Supported on-demand diagnostic tests.
- Network topology visualization.
- Communication fault identification.
- Diagnostic trouble code clearing with appropriate authorization.
- Diagnostic session logging.
- Historical diagnostic comparisons.
- Exportable diagnostic reports.

Provide clear descriptions, affected systems and relevant diagnostic context.

Distinguish between observed facts, documented fault descriptions and inferred possible causes.

Avoid presenting speculative repair recommendations as confirmed diagnoses.

Use FORScan as an independent functional benchmark where lawful and practical, without copying proprietary code or databases.

## 12. Gauges menu

Develop a comprehensive customizable digital dashboard system.

Allow the user to create, edit, save and switch between multiple gauge layouts.

Support:

- Analog circular gauges.
- Digital numeric gauges.
- Horizontal and vertical bar gauges.
- Line graphs.
- Historical trend graphs.
- Minimum and maximum indicators.
- Warning thresholds.
- Peak-value indicators.
- Custom gauge titles.
- Configurable units.
- Configurable colors and themes.
- Configurable ranges.
- Configurable gauge sizes.
- Multiple dashboard pages.
- Drag-and-drop layout editing where appropriate.
- Automatic vehicle PID discovery.
- Manufacturer-specific parameters where validated.
- Data recording and export.
- Replay of recorded driving data.

Potential available parameters include:

- Engine RPM.
- Vehicle speed.
- Coolant temperature.
- Transmission temperature.
- Engine oil temperature.
- Boost pressure.
- Intake air temperature.
- Battery voltage.
- Fuel pressure.
- Fuel economy.
- Engine load.
- Throttle position.
- Individual tire pressure where available.
- Other supported vehicle-specific data.

The actual available gauges must be determined by the connected vehicle and validated PID definitions.

Optimize PID polling and rendering to avoid excessive CAN traffic, diagnostic session conflicts or infotainment performance degradation.

Provide configurable refresh rates with safe enforced limits.

Support a dedicated full-screen dashboard view on the SYNC 3 display.

Investigate factory-compatible application integration, including rapid access to saved dashboards, while preserving normal radio, climate, navigation, phone, camera and emergency functionality.

Dashboard editing and other distracting interactions must be restricted appropriately while driving. Normal dashboard viewing must not interfere with factory safety behavior.

## 13. Data and vehicle compatibility

Build a versioned vehicle knowledge database.

Track:

- Manufacturers and supported vehicle families.
- Model years.
- Vehicle platforms.
- Module families.
- Network assignments.
- Diagnostic addresses.
- Module hardware and firmware compatibility.
- PID definitions.
- Configuration definitions.
- Service procedure definitions.
- Diagnostic trouble code definitions.
- Applicability conditions.
- Validation status.
- Source provenance.
- Licensing information.

Research available open-source Ford diagnostic projects, FMods, CyanLabs, OBDb and other relevant resources.

Review each resource's licensing and accuracy before incorporating it.

Do not assume community-sourced definitions apply universally across Ford vehicles.

Maintain a comprehensive FORScan feature parity matrix with the following states:

- Not researched.
- Documented.
- Implemented.
- Simulator validated.
- Hardware validated.
- Supported with limitations.
- Unsupported.
- Blocked.

Never represent simulator validation as equivalent to physical vehicle validation.

## 14. Safety and reliability

Vehicle integrity is a mandatory architectural requirement.

Implement centralized enforcement for:

- Read-only operation by default.
- Explicit authorization of consequential operations.
- Vehicle identity verification.
- Module identity verification.
- Firmware applicability checks.
- Battery voltage qualification.
- Vehicle stationary-state verification where required.
- Ignition-state requirements.
- Configuration integrity validation.
- Mandatory pre-change backups.
- Transaction ordering.
- Communication timeout handling.
- Connection stability checks.
- Read-back verification.
- Post-operation verification.
- Appropriate recovery guidance.

Do not blindly retry state-changing operations after ambiguous communication failures.

Do not promise automatic rollback when the underlying vehicle module cannot guarantee safe restoration.

Prevent Internet-delivered data from directly triggering vehicle commands.

Do not expose an unauthenticated remote vehicle control service.

Preserve the factory radio's normal operation, including Bluetooth phone functionality, audio, navigation, climate controls, reverse camera and emergency functions.

All physical vehicle tests involving configuration changes, module resets, active routines or firmware operations require an explicitly authorized, documented and appropriately safe validation procedure.

## 15. Installation and recovery

Develop an FMods-compatible USB installation and update mechanism after verifying the actual target environment.

Provide:

- Initial installation package.
- Versioned update packages.
- Installation preflight checks.
- Compatibility verification.
- Package integrity verification.
- Installation logs.
- Uninstallation capability.
- Recovery documentation.
- Safe application rollback where technically supported.
- Preservation of existing homebrew applications and factory functionality.

Do not modify the SYNC bootloader, VIP firmware or critical system files merely to facilitate application integration.

Prefer reversible, isolated application deployment.

## 16. Engineering quality

Establish comprehensive automated testing from the beginning.

Include:

- Unit tests.
- Protocol tests.
- Parser tests.
- Vehicle profile tests.
- Configuration validation tests.
- Simulator integration tests.
- UI tests.
- Recorded-data replay tests.
- Malformed response tests.
- Timeout and disconnect tests.
- Low-voltage scenario tests.
- Interrupted transaction tests.
- Installation and uninstallation tests.
- Performance tests.
- Memory and resource utilization tests.
- Regression tests.

Use deterministic test fixtures.

Establish hardware validation procedures and compare applicable results independently with FORScan.

Track defects, limitations and technical debt.

Avoid unnecessary repository sprawl, duplicated documentation, generated-file accumulation and abandoned experimental implementations.

## 17. Project management and durable documentation

Maintain a concise, authoritative documentation structure containing:

- README.
- Product requirements.
- System architecture.
- Development roadmap.
- Hardware discovery specification.
- Emulator architecture.
- FORScan feature parity matrix.
- Vehicle compatibility matrix.
- Safety architecture.
- Test and qualification strategy.
- Installation and recovery guide.
- Current development status.
- Outstanding Owner actions.
- Architectural decision records where necessary.

Maintain structured milestone checkpoints and meaningful Git commits.

Ensure a future Codex session can determine the exact current state, outstanding work and next actionable development task without requiring access to the original conversation.

Do not report percentages of completion unless supported by an explicitly defined and measurable scope.

## 18. Initial execution priorities

Begin immediately with the following activities:

1. Inspect the existing SyncScan repository and development environment.
2. Preserve existing Owner work.
3. Establish the canonical project structure.
4. Research the actual SYNC 3 homebrew ecosystem.
5. Research the original OBDLink MX Bluetooth adapter.
6. Research existing native SYNC CAN applications and communication interfaces.
7. Establish an initial architecture and FORScan feature parity inventory.
8. Build the non-destructive USB discovery package.
9. Build the macOS discovery ingestion utility.
10. Establish the application simulator.
11. Prototype the five primary touchscreen menus.
12. Establish the automated testing framework.
13. Investigate QNX and APIM emulation.
14. Continue all independent implementation work while awaiting physical discovery results.

Prioritize delivering the USB discovery package as the first Owner-actionable artifact.

When the package is ready, provide:

- Its exact filesystem location.
- Exact USB preparation instructions.
- Exact vehicle execution instructions.
- Required vehicle and ignition conditions.
- Instructions for connecting and pairing the original OBDLink MX if required.
- Expected completion indications.
- Exact instructions for returning the collected data.
- Known limitations.
- Safety and recovery instructions.

Do not require the Owner to manually assemble scripts or edit source code when a packaged solution can be provided.

After discovery results are returned, automatically incorporate them into the architecture, simulator, target toolchain and subsequent development activities.

## 19. Definition of success

SyncScan is ultimately successful when it provides:

- A native, reliable SYNC 3 application.
- An intuitive factory-style touchscreen interface.
- Broad Ford vehicle compatibility.
- Comprehensive module configuration.
- Factory As-Built retrieval and comparison.
- Validated configuration restoration.
- Comprehensive vehicle diagnostics.
- Extensible and validated factory service procedures.
- Customizable live vehicle dashboards.
- Reliable native or OBDLink-based vehicle communication.
- An effective macOS development and simulation environment.
- Reproducible installation and updates.
- Documented recovery mechanisms.
- Comprehensive automated tests.
- Evidence-based functional parity tracking.

Full FORScan parity is the strategic objective, but no capability may be declared supported without appropriate evidence and validation.

Start executing this directive now. Do not stop after presenting a proposal or development plan. Begin implementation and produce working, tested deliverables. Continue autonomously wherever possible, and surface genuine Owner dependencies with precise, actionable instructions.