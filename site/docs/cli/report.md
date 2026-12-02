## Examples

```sh
tempergraph report [7d|30d|all] [--by unit|executor|workflow]   # cost and friction
tempergraph report --supervision                                 # how often runs needed a person
```

Every model call is costed. Where Claude Code does not report a cost, the engine estimates it and marks it as an estimate; it never counts it as zero.
