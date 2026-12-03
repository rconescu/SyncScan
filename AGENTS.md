# SyncScan engineering continuation

Read `docs/STATUS.md`, `docs/MASTER-DIRECTIVE.md` and `docs/SAFETY.md` before changes.
Preserve existing work. Native target ABI and UI framework remain discovery-gated.
No live vehicle transport is qualified. Do not infer transmit authority from CANShadow,
device nodes, simulator success, downloaded definitions, or Owner possession of FORScan.
Discovery must write only to its own USB directory; never collect user databases,
process arguments/environment, general logs, pairing records, or credentials.
Run `./tools/check.sh` after substantive changes. Update the structured checkpoint
and status with actual evidence. Do not mark hardware validation without receipts.
Do not redistribute Ford/QNX binaries. Do not enable physical writes or routines
without a separately authorized, documented validation procedure.
