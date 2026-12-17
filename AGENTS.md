# Snow Origin EmbodiedBand SDK — agent entry point

For deploying, configuring, or integrating an XJ002 V1.68 band, read the [EmbodiedBand SDK skill](.agents/skills/embodiedband-sdk/SKILL.md) first. It selects Python, Viewer, C/C++, or ROS 2, gives a no-device check, and links to the relevant live-capture instructions. You do not need to read the whole repository or install the skill globally.

- Run commands from the SDK root (the folder containing `sdk/`, `examples/`, `samples/`, and `docs/compatibility.json`). If a fresh GitHub checkout lacks these paths, get the SDK source from the `ZK` branch: `git clone --branch ZK https://github.com/Snow-Origin/EmbodiedBand-SDK.git`. Do not switch an existing dirty checkout just to follow this example.
- Read [the compatibility matrix](docs/compatibility.json) in the tree you are deploying. Keep the SDK, hardware revision, and firmware versions distinct. Install in a local environment, run offline checks first, and report hardware checks separately.
- Ordinary setup does not include flashing, provisioning Wi-Fi, changing boot mode, or writing a device identity. Do not perform these as troubleshooting defaults or publish device identifiers, credentials, or recordings.
- [English documentation](docs/README.md) · [简体中文文档](docs/README.md#简体中文)
