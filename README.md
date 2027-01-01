# runcat-netwatch

A lightweight Python script that feeds live macOS networking and basic security stats into [RunCat Neo](https://github.com/runcat-dev/RunCatNeo) using Custom Metrics.

No `sudo`, no external packages (`pip install`), just Python's standard library and built-in macOS commands.

## What it shows

- **Ping (1.1.1.1):** round-trip latency in ms with a rolling line graph (last 30 runs)
- **Listening Ports:** count of unique user-owned TCP ports waiting for connections
- **Active Connections:** count of live `ESTABLISHED` TCP connections
- **Firewall:** macOS Application Firewall status (`ON` / `OFF`)


<img width="212" height="131" alt="netwatchss" src="https://github.com/user-attachments/assets/50ba27e8-f342-4462-ad76-b71ade87792b" />


## Quick start

```bash
chmod +x update-netwatch.py
./update-netwatch.py
```

Then open **RunCat Neo -> Settings -> Metrics -> Custom Metrics -> Add Custom Metrics Source** and select `netwatch.json`.

## Limitations

- Without `sudo`, `lsof` only reports ports and connections owned by your current user (not system/root services).
- Networks that block ICMP (`ping`) will show `Offline` even when web browsing works.

## License

MIT
