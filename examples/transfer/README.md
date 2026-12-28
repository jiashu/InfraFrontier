# Optional example · asynchronous transfer

This example owns the Push/Pull task graph, decisions D-07 and D-08, simulated resources, trace checker and domain-specific review skill. The scheduler treats its tasks like any other project. Use a fresh directory for the demo.

```sh
./infrafrontier --root transfer-demo init --demo
./infrafrontier --root transfer-demo next
make example-transfer
```

The last command replays the [sample trace](../reference/pull.yaml). The [review skill](skills/verify-async-protocol/SKILL.md) can be copied into a matching project before its inputs are reviewed. The [stack policy](../stack/policy.yaml) illustrates repository-specific critical paths, forbidden imports and hardware requirements. Neither is installed automatically.

For the design assumptions see the [worked case](../../doc/design/InfraFrontier.html#part07). Evidence here is illustrative.
