import json
SZ = ["1440x900", "1280x800", "1100x760"]
def st(name, **k):
    d = {"name": name, "screenshot": True, "audit": True}; d.update(k); return d
def ev(js): return "(function(){var I=window.__dc.inst; " + js + "; return 1})()"
for L in ["guided", "standard", "expert", "author"]:
    s = [st("rest", wait="idle", texts=True)]
    for p in ["meta", "state", "settings", "params", "arrange"]:
        s.append(st("page_" + p, click="tour:rail-" + p, texts=True)); s.append({"name": "close_" + p, "key": "Escape"})
    s.append(st("page_tours", click="tour:tutorials", texts=True)); s.append({"name": "close_t", "key": "Escape"})
    for m, panels in [("Culture", ["map", "stats", "raster", "trace"]), ("Spikes", ["map", "well", "raster", "isi"]), ("Bursts", ["map", "stats", "raster", "bursts"])]:
        s.append(st("mode_" + m, eval=ev("I.setState({mode:'%s',preset:'%s',arr:null,slots:null,more:null,page:null})" % (m, m)), texts=True))
        for p in panels:
            s.append(st("more_%s_%s" % (m, p), click="tour:more-" + p)); s.append({"name": "esc", "key": "Escape"})
    json.dump({"frame": "Analysis", "sizes": SZ, "props": {"layer": L}, "steps": s}, open("scen/an_%s.json" % L, "w"), indent=0)
# views of the analysis (expert, three sizes)
V = [st("rest", wait="idle"),
     st("map_interp", eval=ev("I.setState({mapMode:'interp',mapSmooth:0})")),
     st("map_interp_s30", eval=ev("I.setState({mapMode:'interp',mapSmooth:30})")),
     st("map_interp_excl", eval=ev("I.setState({mapMode:'interp',mapSmooth:0,excl:[0,1,48,49,250,251,252,298,299,300]})")),
     st("raw_all_map", eval=ev("I.setState({excl:[],rView:'raw',showBursts:true})")),
     st("raw_all_map_zoom", eval=ev("I.setState({win:{z:5,v0:26.07}})")),
     st("raw_few_lines", eval=ev("I.setState({win:null,sel:[0,1,2,48,49,50,96,97],rSel:'selected',showBursts:true})")),
     st("raw_few_lines_zoom", eval=ev("I.setState({win:{z:6,v0:26.07}})")),
     st("overlay", eval=ev("I.setState({win:null,rView:'raster',rSel:null,sel:[],overlay:true,showBursts:true})")),
     st("well_smooth", eval=ev("I.setState({overlay:false,mode:'Spikes',preset:'Spikes',arr:null,slots:null,wellSmooth:1})")),
     st("isi_three", eval=ev("I.setState({sel:[49,293,388]})")),
     st("isi_one", eval=ev("I.setState({sel:[49]})")),
     st("box_compare", eval=ev("I.setState({sel:[],mode:'Culture',preset:'Culture',arr:null,slots:null,stats_compare:['culture_01','culture_02']})")),
     st("box_compare_beyond", eval=ev("I.setState({stats_points:'beyond'})")),
     st("box_compare_span", eval=ev("I.setState({stats_points:'all',span:[20,28]})")),
     st("rec_chooser", click="tour:rec"),
     {"name": "esc", "key": "Escape"},
     st("wait", eval=ev("I.setState({span:[1.5,19.5]})"), waitMax=150),
     st("wait_settled", wait="idle"),
     st("expand_raster", eval=ev("I.setState({span:null,expand:'raster'})")),
     st("font_lora", eval=ev("I.setState({expand:null,font:'Lora'})")),
     st("explain_on", eval=ev("I.setState({font:'Lato',explOn:true})"), click="tour:more-map"),
     ]
for i, a in enumerate(["one", "main-strip", "two-rows", "rows-three", "two-columns", "side-main", "side-two", "side2-two", "side2-strip", "side3-strip", "top3-main", "top4-strip"]):
    V.append(st("arr_" + a, eval=ev("var A=I._ARRS().arrangements['%s']; I.setState({page:null,more:null,arr:'%s',slots:I._core().reflow({s1:'map',s2:'raster',s3:'stats',s4:'trace',s5:'probe',s6:'isi'},A,I._shape.bind(I))})" % (a, a))))
json.dump({"frame": "Analysis", "sizes": SZ, "props": {"layer": "expert"}, "steps": V}, open("scen/an_views.json", "w"), indent=0)
# ---------------- workbench
for L in ["guided", "standard", "expert", "author"]:
    s = [st("rest", wait="idle", texts=True)]
    for p in ["meta", "state", "settings", "comply", "arrange"]:
        s.append(st("page_" + p, eval=ev("I.setState({page:'%s',more:null})" % p), texts=True))
    s.append(st("page_tours", eval=ev("I.setState({page:'tours'})"), texts=True)); s.append(st("close", eval=ev("I.setState({page:null})")))
    for pr, panels in [("Signal", ["raster", "trace"]), ("Activity", ["map", "stats", "raster", "trace"]), ("Windows", ["raster", "trace"]), ("Everything", ["probe", "map", "stats", "checks", "raster", "trace"])]:
        s.append(st("preset_" + pr, eval=ev("I._pickPreset('%s'); I.setState({page:null,more:null})" % pr), texts=True))
        for p in panels:
            s.append(st("more_%s_%s" % (pr, p), eval=ev("I.setState({more:'%s'})" % p))); s.append({"name": "nomore", "eval": ev("I.setState({more:null})")})
    json.dump({"frame": "PrepBench", "sizes": SZ, "props": {"layer": L}, "steps": s}, open("scen/bench_%s.json" % L, "w"), indent=0)
V = [st("rest", wait="idle"),
     st("activity", eval=ev("I._pickPreset('Activity')")),
     st("map_interp", eval=ev("I.setState({mapMode:'interp',mapSmooth:0})")),
     st("map_interp_s30", eval=ev("I.setState({mapMode:'interp',mapSmooth:30})")),
     st("map_interp_hand", eval=ev("I.setState({hand:[248,249,250,296,297,298]})")),
     st("box_compare", eval=ev("I.setState({hand:[],statsCompare:['culture_02']})")),
     st("box_beyond", eval=ev("I.setState({statsPoints:'beyond'})")),
     st("windows", eval=ev("I._pickPreset('Windows')")),
     st("windows_whole", eval=ev("I.setState({t0:0,len:30})")),
     st("signal_raw", eval=ev("I._pickPreset('Signal'); I.setState({t0:10,len:10})")),
     st("signal_raw_win", eval=ev("I.setState({showWin:true})")),
     st("signal_raw_nothr", eval=ev("I.setState({showWin:false,showThr:false})")),
     st("rec_culture02", eval=ev("I.setState({showThr:true,rec:1})")),
     st("rec_chooser", click="tour:rec-chooser"),
     {"name": "esc", "key": "Escape"},
     st("wait", eval=ev("I.setState({rec:0,t0:3})"), waitMax=150),
     st("wait_settled", wait="idle"),
     st("zoom_raw", eval=ev("I.setState({zoom:'raw'})")),
     st("zoom_raster", eval=ev("I.setState({zoom:'raster'})")),
     st("font_lora", eval=ev("I.setState({zoom:null,font:'Lora'})")),
     st("everything", eval=ev("I.setState({font:'Lato'}); I._pickPreset('Everything')")),
     ]
for a in ["one", "main-strip", "two-rows", "rows-three", "two-columns", "side-main", "side-two", "side2-two", "side2-strip", "side3-strip", "top3-main", "top4-strip"]:
    V.append(st("arr_" + a, eval=ev("I._pickPreset('Everything'); I._pickArr('%s')" % a)))
json.dump({"frame": "PrepBench", "sizes": SZ, "props": {"layer": "expert"}, "steps": V}, open("scen/bench_views.json", "w"), indent=0)
