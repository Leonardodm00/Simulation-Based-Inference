// Stand-in for the canvas's uploaded Three.js bundle (r187 with OrbitControls, EffectComposer, UnrealBloomPass,
// RoundedBoxGeometry; CONTRACT.md), built from the npm package three@0.187.0 for the node checks only. Sets window.THREE.
'use strict';
const T = require('three');
const add = Object.assign({}, T,
  require('three/examples/jsm/controls/OrbitControls.js'),
  require('three/examples/jsm/postprocessing/EffectComposer.js'),
  require('three/examples/jsm/postprocessing/RenderPass.js'),
  require('three/examples/jsm/postprocessing/UnrealBloomPass.js'),
  require('three/examples/jsm/postprocessing/OutputPass.js'),
  require('three/examples/jsm/geometries/RoundedBoxGeometry.js'));
(typeof window !== 'undefined' ? window : globalThis).THREE = add;
