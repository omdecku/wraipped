.PHONY: test demo shots

test:
	python -B -m unittest discover -s tests -q
	python -B examples/make_demo_stats.py --check

demo:
	python -B scripts/render.py examples/demo.json build/WRAIPPED.html --stats examples/demo-stats.json

shots:
	node scripts/demo_browser.cjs --shots
