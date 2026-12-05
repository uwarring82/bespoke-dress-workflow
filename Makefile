MEAS ?= specs/measurements/example-size-38.yaml
DESIGNS := new-look etui

.PHONY: reference test clean $(DESIGNS)

reference: $(DESIGNS)

$(DESIGNS):
	dresswork build --design specs/designs/$@.yaml --measurements $(MEAS) --out build/$@

test:
	python -m pytest -q

clean:
	rm -rf build
