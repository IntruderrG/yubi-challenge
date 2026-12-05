IMAGE := yubi-bond-engine

run:
	docker build -t $(IMAGE) .
	docker run --rm $(IMAGE)

test:
	python -m pytest -q