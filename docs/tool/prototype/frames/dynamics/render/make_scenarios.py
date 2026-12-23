"""Writes the Neuronal dynamics frame's render scenarios: sc_walk.json (the layout's own interactions, 1440 x 900:
the three dimensions of the path, the playback at several times in 3D, rotation, a selected burst, the activity as a
rate, the decay, the loadings, motion off, problems, the Run panel on both routes, the Configuration page, a splitter
dragged) and sc_<layer>.json (every layer at the three sizes: rest, running, ran, each popover kind, each rail page,
the Run panel, the settings, the playback preset at two times, expanded).
Usage: python3 make_scenarios.py [frame]; then, in the render tool's folder,
flock /tmp/heavy.lock node render.js <this folder>/sc_walk.json --out <out>/walk"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
FRAME = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/frames_d232/dyn/Dynamics.dc.html'
I = 'window.__dc.inst'
FREEZE = "(function(){var c=%s;c._hostExtra={timer:{set:function(){return 0},clear:function(){}}};c.setState({runSel:{rates:true,pca:true}},function(){c._runGo()});return 1})()" % I
THAW = "(function(){var c=%s;c._hostExtra=null;c._compute('rates','local');c._compute('pca','local');c.setState({running:null});return 1})()" % I


def S(name, **k):
    d = {'name': name, 'screenshot': True, 'audit': True}
    d.update(k)
    return d


def at(t, dims=None):
    extra = (",dims:%s" % json.dumps(dims)) if dims else ''
    return "%s.setState({playing:false,play:%s%s})" % (I, t, extra)


walk = {'frame': FRAME, 'sizes': ['1440x900'], 'steps': [
    S('rest'),
    S('rest-playback', eval="%s._applyPreset('playback')" % I),
    {'eval': "%s._applyPreset('overview')" % I},
    S('ran', click='tour:run-go', waitMax=30000),
    {'name': 'timing', 'eval': "(function(){var c=%s,t0=performance.now();c._compute('rates','local');var t1=performance.now();c._compute('pca','local');var t2=performance.now();return {rates_ms:Math.round(t1-t0),pca_ms:Math.round(t2-t1),cbErr:(c._cbErr||[]).length}})()" % I},
    S('picker', click='tour:tool-path-pick'),
    S('picker-regions', click='tour:tool-picker-regions'),
    S('picker-sub2', click='tour:row-regions-r2'),
    {'key': 'Escape'}, {'key': 'Escape'},
    S('selection-shared', eval="%s._applyPreset('overview')" % I),
    S('picker-loadings', click='tour:tool-loadings-pick'), {'key': 'Escape'}, {'key': 'Escape'},
    S('activity-selection', eval="%s._applyPreset('playback')" % I),
    {'eval': "%s._applyPreset('overview')" % I}, {'eval': "%s.kitSelect([],'set')" % I},
    S('expanded-companions', click='tour:expand-path'), {'click': 'tour:expand-path'},
    S('path3d-t1.1', eval=at(1.1)),
    S('path2d', click='tour:dim-path-2'),
    S('path1d', click='tour:dim-path-1'),
    {'click': 'tour:dim-path-3'},
    S('rotated', eval="%s.setState({cams:{path:{3:{dim:3,ax:[0,1,2],z:1.15,px:0,py:0,yaw:1.9,pitch:0.25}}}})" % I),
    S('select-burst', eval="%s.kitSelect(['b3','w3'],'set')" % I),
    {'eval': "%s.kitSelect([],'set')" % I},
    S('info-path', click='tour:info-path'), {'key': 'Escape'},
    S('params-path', click='tour:params-path'), {'key': 'Escape'},
    S('flag', click='tour:status-path'), {'key': 'Escape'},
    S('more-path', click='tour:more-path'), {'key': 'Escape'},
    S('decay-all', eval="%s.setState({more:{decay:{kmax:1000},loadings:{comp:2}}})" % I),
    {'eval': "%s.setState({more:{}})" % I},
    S('playback', eval="%s._applyPreset('playback')" % I),
    S('play-t1.15', eval=at(1.15)),
    S('play-t4.2', eval=at(4.2)),
    S('play-t9.0', eval=at(9.0)),
    S('play-t14.3', eval=at(14.3)),
    S('play-t26.3', eval=at(26.3)),
    S('play-window', eval="(function(){var c=%s;c.kitSetTime(10,17.5,'move');c.setState({play:14.3,more:{play:{tail:5}}});return 1})()" % I),
    S('play-trail', eval="(function(){var c=%s;c.setState({more:{play:{tail:2,reveal:'trail'}},play:14.25,scrubbed:true});return 1})()" % I),
    S('play-trail-t16.9', eval="%s.setState({play:16.9})" % I),
    S('speed-2x', eval="%s.setState({speed:2,more:{play:{tail:1,reveal:'shadow'}}})" % I),
    S('play-2d', eval=at(14.3, {'play': 2})),
    S('play-1d', eval=at(14.3, {'play': 1})),
    {'eval': at(10.0, {'play': 3})},
    S('playing', click='tour:timenav-play', wait=1500),
    {'click': 'tour:timenav-play'},
    S('rate', eval="%s.setState({more:{activity:{show:'rate'}}})" % I),
    S('motion-off', eval="%s.setState({motion:false,playing:false})" % I),
    {'eval': "%s.setState({motion:true})" % I},
    S('playall', eval="%s._applyPreset('playall')" % I),
    S('overview', eval="%s._applyPreset('overview')" % I),
    S('running', eval=FREEZE, wait=600), {'eval': THAW},
    S('runpanel-local', click='tour:run-open'), {'key': 'Escape'},
    {'click': 'tour:route-hpc'}, S('runpanel-hpc', click='tour:run-open'), {'key': 'Escape'}, {'click': 'tour:route-local'},
    S('problems', eval="(function(){var c=%s;c._setParam('span_start',29.5);c.setState({rp:true,probOpen:'Span too short:dynamics.span.start_s'});return 1})()" % I), {'key': 'Escape'},
    {'eval': "%s._setParam('span_start',0)" % I},
    S('stale', eval="%s._setParam('smooth_s',0.2)" % I),
    S('config', click='tour:rail-config'), {'click': 'tour:sheet-close'},
    {'eval': "%s._setParam('smooth_s',0.1)" % I},
    S('arrange', click='tour:rail-arrange'), {'click': 'tour:sheet-close'},
    S('split-drag', eval="(function(){var c=%s;c.setState({dragKey:'root:0'});c._moveSplit('root',0,-120);return 1})()" % I),
    S('split-after', eval="%s.setState({dragKey:null})" % I),
    S('light', eval="%s.setState({pal:'forest'})" % I),
    {'eval': "(function(){var c=%s;c.kitSelect(['b3','e104','e151','e152','e198','e199','e200','e201','e202','e247'],'set');return 1})()" % I},
] + sum([[S('pal-%s-overview' % pal, eval="(function(){var c=%s;c.setState({pal:'%s'});c._applyPreset('overview');return 1})()" % (I, pal)),
          S('pal-%s-picker' % pal, click='tour:tool-path-pick'), {'key': 'Escape'}, {'key': 'Escape'},
          S('pal-%s-activity' % pal, eval="%s._applyPreset('playback')" % I)] for pal in ('olive', 'teal', 'rose', 'forest')], []) + [
    {'eval': "(function(){var c=%s;c.setState({pal:null});c.kitSelect([],'set');c._applyPreset('overview');return 1})()" % I},
    S('culture03', eval="(function(){var c=%s;c.setState({pal:null});c.renderVals().subjSet({target:{value:'culture_03'}});return 1})()" % I),
    S('culture03-ran', click='tour:run-go', waitMax=30000),
    # commit B (block 99): another share of electrodes in a burst; a PCA the engine refuses (electrode 0 is silent)
    {'eval': "(function(){var c=%s;c.renderVals().subjSet({target:{value:'culture_01'}});c._setParam('burst_min_fraction',0.2);return 1})()" % I},
    S('burst-share-params', click='tour:params-path'), {'key': 'Escape'},
    S('burst-share-ran', click='tour:run-go', waitMax=30000),
    {'eval': "(function(){var c=%s;c._setParam('burst_min_fraction',0.05);c._setParam('electrodes',[0,104]);c._setParam('n_keep',1);return 1})()" % I},
    S('pca-refused', click='tour:run-go', waitMax=30000),
    {'name': 'cberr', 'eval': "(function(){var c=%s;return {cbErr:(c._cbErr||[]).slice(0,5)}})()" % I},
]}
json.dump(walk, open(HERE + 'sc_walk.json', 'w'), indent=1)
for L in ('guided', 'standard', 'expert', 'author'):
    sc = {'frame': FRAME, 'sizes': ['1440x900', '1280x800', '1100x760'], 'props': {'layer': L}, 'steps': [
        S('rest'),
        S('running', eval=FREEZE, wait=600), {'eval': THAW},
        S('culture03-rest', eval="(function(){var c=%s;c.renderVals().subjSet({target:{value:'culture_03'}});return 1})()" % I),
        S('culture03-realrun', click='tour:run-go', waitMax=30000),
        {'eval': "(function(){var c=%s;c.renderVals().subjSet({target:{value:'culture_01'}});return 1})()" % I},
        S('ran', eval="%s.setState({play:4.2})" % I),
        S('info', click='tour:info-path'), {'key': 'Escape'},
        S('info-decay', click='tour:info-decay'), {'key': 'Escape'},
        S('params', click='tour:params-path'), {'key': 'Escape'},
        S('status', click='tour:status-path'), {'key': 'Escape'},
        S('more', click='tour:more-loadings'), {'key': 'Escape'},
        S('arrange', click='tour:rail-arrange'), S('config', click='tour:rail-config'), S('tours', click='tour:rail-tours'), S('data', click='tour:rail-data'), {'click': 'tour:sheet-close'},
        S('runpanel', click='tour:run-open'), {'key': 'Escape'},
        S('settings', click='tour:settings-open'), {'key': 'Escape'},
        {'eval': "(function(){var c=%s;c.setState({explain:true,pop:{kind:'params',panel:'path'}});return 1})()" % I},
        S('explain-i', click='tour:explain-par-smooth_s'), {'eval': "%s.setState({explain:false,pop:null,exOpen:null})" % I},
        S('probe-all-subregions', click='tour:tool-path-pick'), {'key': 'Escape'}, {'key': 'Escape'},
        S('layouts-menu', click='tour:layouts-open'), {'key': 'Escape'},
        S('explanations-on', eval="%s.setState({explain:true,rp:true})" % I), {'eval': "%s.setState({explain:false,rp:false})" % I},
        S('realrun-hpc', eval="(function(){var c=%s;c.setState({route:'hpc',rp:true});return 1})()" % I), {'key': 'Escape'}, {'eval': "%s.setState({route:'local'})" % I},
        S('playback', eval="%s._applyPreset('playback')" % I),
        S('play-t4.2', eval=at(4.2)),
        S('play-t16.95', eval=at(16.95)),
        S('info-play', click='tour:info-play'), {'key': 'Escape'},
        {'eval': "%s._applyPreset('overview')" % I},
        S('expanded', click='tour:expand-path')]}
    json.dump(sc, open(HERE + 'sc_%s.json' % L, 'w'), indent=1)
print('written', HERE)
# the picker's scenes at the three sizes (the kit's kit_probe.js since 7cf31e2)
pick = {'frame': FRAME, 'sizes': ['1440x900', '1280x800', '1100x760'], 'steps': [
    S('ran', click='tour:run-go', waitMax=30000),
    S('picker', click='tour:tool-path-pick'),
    S('regions', click='tour:tool-picker-regions'),
    S('sub2', click='tour:row-regions-r2'),
    {'key': 'Escape'}, {'key': 'Escape'},
    S('loadings-shared', eval="%s.kitSelect(['e104'],'add')" % I),
    S('picker-loadings', click='tour:tool-loadings-pick'), {'key': 'Escape'}, {'key': 'Escape'},
    S('activity', eval="%s._applyPreset('playback')" % I),
    S('picker-activity', click='tour:tool-activity-pick'), {'key': 'Escape'}, {'key': 'Escape'},
    S('expanded', click='tour:expand-activity')]}
json.dump(pick, open(HERE + 'sc_picker.json', 'w'), indent=1)
# the colours round: rest and a real run (standard, 1440 x 900), then on each palette the picker with all nine
# subregions and its Regions list open, over the trajectories with their bursts
col = {'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'standard'}, 'steps': [
    S('rest'), S('realrun', click='tour:run-go', waitMax=30000)]}
for pal in ('olive', 'teal', 'rose', 'forest'):
    col['steps'] += [{'eval': "(function(){var c=%s;c.setState({pal:'%s'});c._applyPreset('overview');return 1})()" % (I, pal)},
                     {'click': 'tour:tool-path-pick'}, S('pal-%s-regions' % pal, click='tour:tool-picker-regions'), {'key': 'Escape'}, {'key': 'Escape'},
                     S('pal-%s-activity' % pal, eval="%s._applyPreset('playback')" % I)]
json.dump(col, open(HERE + 'sc_colours.json', 'w'), indent=1)
# the burst round (D-277): Trajectories + Components in time and Playback + Activity on the four palettes, after a real run
bur = {'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'standard'}, 'steps': [
    S('rest'), S('realrun', click='tour:run-go', waitMax=30000)]}
for pal in ('olive', 'teal', 'rose', 'forest'):
    bur['steps'] += [S('pal-%s-trajectories' % pal, eval="(function(){var c=%s;c.setState({pal:'%s',play:14.3});c._applyPreset('overview');return 1})()" % (I, pal)),
                     S('pal-%s-playback-raster' % pal, eval="(function(){var c=%s;c._applyPreset('playback');c.kitSetTime(10,17.5,'move');c.setState({play:14.3,more:{activity:{show:'raster'}}});return 1})()" % I),
                     S('pal-%s-playback-rate' % pal, eval="%s.setState({more:{activity:{show:'rate'}}})" % I),
                     {'eval': "(function(){var c=%s;c.kitSetTime(0,30,'move');c.setState({more:{}});return 1})()" % I}]
json.dump(bur, open(HERE + 'sc_bursts.json', 'w'), indent=1)
# the freeze (wave 0): rest and a real run (standard, 1440 x 900), then every tour step with its card, the target's,
# the highlight's and the card's rectangles measured (after a run, so that every panel's targets exist)
TJ = json.load(open(os.path.join(HERE, '..', 'dynamics.tours.json')))
frz = {'frame': FRAME, 'sizes': ['1440x900'], 'props': {'layer': 'standard'}, 'steps': [S('rest'), S('realrun', click='tour:run-go', waitMax=30000)]}
MEAS = "(function(){var t=document.querySelector('[data-tour=\"%s\"]'),r=document.querySelector('.kt-ring'),c=document.querySelector('.kt-coach');function R(e){if(!e)return null;var b=e.getBoundingClientRect();return [Math.round(b.left),Math.round(b.top),Math.round(b.width),Math.round(b.height)];}return JSON.stringify({target:R(t),ring:R(r),coach:R(c),step:'%s'})})()"
for t in TJ['tours']:
    for i, st in enumerate(t['steps']):
        frz['steps'] += [{'eval': "%s.setState({tour:{id:'%s',i:%d}})" % (I, t['id'], i)},
                         dict(S('tour-%s-%d' % (t['id'], i), eval=MEAS % (st['target'], '%s:%d' % (t['id'], i))))]
frz['steps'].append({'eval': "%s.setState({tour:null})" % I})
json.dump(frz, open(HERE + 'sc_freeze.json', 'w'), indent=1)
