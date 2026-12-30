# Contributing

Start from a clean branch. Reproduce a problem in a disposable fixture and add a failing regression before changing a gate. Keep public fixtures fictional and vendor-neutral. Explain which failure the new check prevents and how to reverse it.

For changes to managed files, regenerate the source inventory, inspect the diff and stage new public files deliberately. Check executable bits and run from the Git root.

```sh
scripts/bootstrap --inventory-only
git diff --check
python3 -I -B factory/ci.py --self-test
python3 -I -B factory/security.py --history
```

The history check requires a full clone. Self-tests discover tracked files. Run them again in a clean checkout. Use actionlint on workflow changes. In Actions, the upstream repository runs template tests automatically. Other repository identities use the application gate, including forks. Fork authors can run the local self-test command. A pull request into the upstream repository runs its own checks.

Ask an independent reviewer to inspect changes to enforcement and to try a failing case. Only merge after the exact candidate passes. Release owners bump .factory-version before updating the lock for a new published version. Never silently replace a released tag. Update the changelog, run release preflight and check a fresh consumer installation.
