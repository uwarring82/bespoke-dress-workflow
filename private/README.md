# private/

Everything in this folder except this README is ignored by git.

Put real measurements here, e.g. `private/measurements.yaml`, and build into
`private/build/`:

```bash
dresswork build --design specs/designs/new-look.yaml \
                --measurements private/measurements.yaml \
                --out private/build/new-look
```

The generated tech pack contains body measurements. Share it with the atelier
directly, not through the repository.
