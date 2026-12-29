"""Generates KitDemo.dc.html: the kit's demo frame (README.md, "A worked example").
Usage: python3 demo_data.py; python3 gen_demo.py [out_dir]   (default /home/claude/work/frames_d232/kit)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path.insert(0, os.path.dirname(HERE.rstrip('/')))
import kit_build  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/kit'
data = json.load(open(os.path.join(OUT, 'data', 'demo_data.json')))
data['model'] = kit_build.placeholder_model(6)
data['subjects'] = kit_build.subject_options(['culture_01', 'culture_02'])
tours = json.load(open(HERE + 'demo.tours.json', encoding='utf8'))
props = {"preset": {"editor": "enum", "options": ["overview", "space", "single"], "default": "overview"}}
print('written', kit_build.build('Kit demo', [HERE + 'demo_layout.js'], data, os.path.join(OUT, 'KitDemo.dc.html'), tours=tours, props=props))
# (2026-12-13, risk test A) the same demo with "Summaries" and "Embedding" run through a fake asynchronous host
data_async = dict(data, asyncDemo={'ms': {'summaries': 2400, 'embedding': 2400}, 'fail': None})
print('written', kit_build.build('Kit demo, asynchronous steps', [HERE + 'demo_layout.js'], data_async, os.path.join(OUT, 'KitDemoAsync.dc.html'), tours=tours, props=props))
# (2026-12-22, README (13)) the same demo with a host: demo_host.js stands in for the application's kit_host.js
print('written', kit_build.build('Kit demo, with a host', [HERE + 'demo_layout.js', HERE + 'demo_host.js'], data, os.path.join(OUT, 'KitDemoHost.dc.html'), tours=tours, props=props))
# (2026-12-22, README (14)) what the application's pages need of the kit, each once: demo_needs.js adds them to the demo
print('written', kit_build.build('Kit demo, the pages\u2019 needs', [HERE + 'demo_layout.js', HERE + 'demo_needs.js'], data, os.path.join(OUT, 'KitDemoNeeds.dc.html'), tours=tours, props=props))
# (2026-12-27, README (16)) the same demo with two views, Settings and Results: demo_views.js adds `views` and a tool that sets
props2 = dict(props, phase={"editor": "enum", "options": ["auto", "settings", "results"], "default": "auto"})
tours2 = json.load(open(HERE + 'demo_views.tours.json', encoding='utf8'))
# from Results to a button of the board that is still sliding in: demo/render/sc_ring.json measures the highlight (README (22))
tour3 = [{'id': 'ring', 'title': 'Results, then settings', 'about': 'From a result to the next stage.', 'minutes': 1, 'steps': [
    {'target': 'card-with', 'title': 'Computed with', 'text': 'This card says what each stage was computed with.', 'open': {'phase': 'results'}},
    {'target': 'stage-foot-enc', 'title': 'The next stage', 'text': 'A stage runs from its own button.', 'open': {'phase': 'settings'}},
    {'target': 'card-with', 'title': 'Back to the results', 'text': 'The results only show.', 'open': {'phase': 'results'}},
    {'target': 'stage-foot-net', 'title': 'Another stage', 'text': 'Each stage has its button at the end of its line.', 'open': {'phase': 'settings'}}]}]
print('written', kit_build.build('Kit demo, two views', [HERE + 'demo_layout.js', HERE + 'demo_views.js'], data, os.path.join(OUT, 'KitDemoViews.dc.html'), tours=tours2, props=props2))
# (2026-12-29, README (18)) the board with one, three and four stages; without tutorials
for n in (1, 3, 4, 'card'):
    print('written', kit_build.build('Kit demo, a step filled by a card' if n == 'card' else 'Kit demo, %d stage%s' % (n, 's' if n > 1 else ''), [HERE + 'demo_layout.js', HERE + 'demo_stages.js'], dict(data, stagesDemo=n), os.path.join(OUT, 'KitDemoStages%s.dc.html' % str(n).capitalize()), tours={'frame': 'KitDemoStages%s' % str(n).capitalize(), 'data': tours2['data'], 'tours': tour3 if n == 3 else []}, props=props2))
print('written', kit_build.build('Kit demo, a stage that is held', [HERE + 'demo_layout.js', HERE + 'demo_stages.js'], dict(data, stagesDemo=4, stagesHeld=True), os.path.join(OUT, 'KitDemoStagesHeld.dc.html'), tours={'frame': 'KitDemoStagesHeld', 'data': tours2['data'], 'tours': []}, props=props2))
