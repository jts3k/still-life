{
 "patcher": {
  "fileversion": 1,
  "appversion": {
   "major": 8,
   "minor": 6,
   "revision": 0,
   "architecture": "x64",
   "modernui": 1
  },
  "classnamespace": "box",
  "rect": [
   80.0,
   100.0,
   968.0,
   298.0
  ],
  "openinpresentation": 1,
  "default_fontsize": 12.0,
  "default_fontface": 0,
  "default_fontname": "Arial",
  "gridonopen": 1,
  "gridsize": [
   15.0,
   15.0
  ],
  "boxes": [
   {
    "box": {
     "id": "obj-1",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      32,
      28,
      326,
      24
     ],
     "text": "1  Listen",
     "fontsize": 15.0,
     "fontface": 1
    }
   },
   {
    "box": {
     "id": "obj-2",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      32,
      52,
      326,
      20
     ],
     "text": "Audio in, to 16 kHz chunks for the script"
    }
   },
   {
    "box": {
     "id": "obj-3",
     "maxclass": "panel",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      20,
      20,
      350,
      560
     ],
     "background": 1,
     "mode": 0,
     "bgcolor": [
      0.86,
      0.87,
      0.84,
      1
     ],
     "rounded": 8,
     "ignoreclick": 1
    }
   },
   {
    "box": {
     "id": "obj-4",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "patching_rect": [
      40,
      90,
      54,
      22
     ],
     "text": "adc~ 1"
    }
   },
   {
    "box": {
     "id": "obj-5",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      110,
      90,
      200,
      20
     ],
     "text": "change the 1 for another input"
    }
   },
   {
    "box": {
     "id": "obj-6",
     "maxclass": "newobj",
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "patching_rect": [
      40,
      130,
      47,
      22
     ],
     "text": "*~ 1."
    }
   },
   {
    "box": {
     "id": "obj-7",
     "maxclass": "live.meter~",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "patching_rect": [
      180,
      160,
      10,
      60
     ],
     "presentation": 1,
     "presentation_rect": [
      134,
      30,
      8,
      130
     ]
    }
   },
   {
    "box": {
     "id": "obj-8",
     "maxclass": "newobj",
     "numinlets": 3,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "patching_rect": [
      40,
      180,
      117,
      22
     ],
     "text": "lores~ 6500 0.3"
    }
   },
   {
    "box": {
     "id": "obj-9",
     "maxclass": "newobj",
     "numinlets": 3,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "patching_rect": [
      40,
      220,
      117,
      22
     ],
     "text": "lores~ 6500 0.3"
    }
   },
   {
    "box": {
     "id": "obj-10",
     "maxclass": "newobj",
     "numinlets": 3,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "patching_rect": [
      40,
      290,
      215,
      22
     ],
     "text": "record~ ---stillvoice @loop 1"
    }
   },
   {
    "box": {
     "id": "obj-11",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      180,
      250,
      82,
      22
     ],
     "text": "loadmess 1"
    }
   },
   {
    "box": {
     "id": "obj-12",
     "maxclass": "newobj",
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      "float"
     ],
     "patching_rect": [
      40,
      330,
      96,
      22
     ],
     "text": "snapshot~ 40"
    }
   },
   {
    "box": {
     "id": "obj-13",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      40,
      370,
      257,
      22
     ],
     "text": "js still-voice-ear.js ---stillvoice"
    }
   },
   {
    "box": {
     "id": "obj-14",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      40,
      410,
      75,
      22
     ],
     "text": "s ---node"
    }
   },
   {
    "box": {
     "id": "obj-15",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "float",
      "bang"
     ],
     "patching_rect": [
      40,
      480,
      194,
      22
     ],
     "text": "buffer~ ---stillvoice 4000"
    }
   },
   {
    "box": {
     "id": "obj-16",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      402,
      28,
      666,
      24
     ],
     "text": "2  Mind",
     "fontsize": 15.0,
     "fontface": 1
    }
   },
   {
    "box": {
     "id": "obj-17",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      402,
      52,
      666,
      20
     ],
     "text": "The script transcribes, learns and decides what to say. The gate opens once it has started"
    }
   },
   {
    "box": {
     "id": "obj-18",
     "maxclass": "panel",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      390,
      20,
      690,
      560
     ],
     "background": 1,
     "mode": 0,
     "bgcolor": [
      0.86,
      0.87,
      0.84,
      1
     ],
     "rounded": 8,
     "ignoreclick": 1
    }
   },
   {
    "box": {
     "id": "obj-19",
     "maxclass": "newobj",
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      410,
      220,
      138,
      22
     ],
     "text": "gate"
    }
   },
   {
    "box": {
     "id": "obj-20",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      410,
      90,
      82,
      22
     ],
     "text": "r ---ready"
    }
   },
   {
    "box": {
     "id": "obj-21",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "int"
     ],
     "patching_rect": [
      410,
      130,
      40,
      22
     ],
     "text": "t 1"
    }
   },
   {
    "box": {
     "id": "obj-22",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      530,
      130,
      103,
      22
     ],
     "text": "prepend param"
    }
   },
   {
    "box": {
     "id": "obj-23",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      530,
      90,
      82,
      22
     ],
     "text": "r ---param"
    }
   },
   {
    "box": {
     "id": "obj-24",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      640,
      90,
      82,
      22
     ],
     "text": "r ---synth"
    }
   },
   {
    "box": {
     "id": "obj-25",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      660,
      160,
      75,
      22
     ],
     "text": "r ---node"
    }
   },
   {
    "box": {
     "id": "obj-26",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      410,
      290,
      348,
      22
     ],
     "text": "node.script still-voice.js @autostart 1 @watch 0"
    }
   },
   {
    "box": {
     "id": "obj-27",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 8,
     "outlettype": [
      "",
      "",
      "",
      "",
      "",
      "",
      "",
      ""
     ],
     "patching_rect": [
      410,
      360,
      648,
      22
     ],
     "text": "route mouth heard partial said status ui ready"
    }
   },
   {
    "box": {
     "id": "obj-28",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      410,
      430,
      82,
      22
     ],
     "text": "s ---mouth"
    }
   },
   {
    "box": {
     "id": "obj-29",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      500,
      430,
      82,
      22
     ],
     "text": "s ---heard"
    }
   },
   {
    "box": {
     "id": "obj-30",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      680,
      430,
      75,
      22
     ],
     "text": "s ---said"
    }
   },
   {
    "box": {
     "id": "obj-31",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      770,
      430,
      89,
      22
     ],
     "text": "s ---status"
    }
   },
   {
    "box": {
     "id": "obj-32",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      860,
      430,
      61,
      22
     ],
     "text": "s ---ui"
    }
   },
   {
    "box": {
     "id": "obj-33",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      950,
      430,
      82,
      22
     ],
     "text": "s ---ready"
    }
   },
   {
    "box": {
     "id": "obj-34",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1112,
      28,
      316,
      24
     ],
     "text": "3  Speak",
     "fontsize": 15.0,
     "fontface": 1
    }
   },
   {
    "box": {
     "id": "obj-35",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1112,
      52,
      316,
      20
     ],
     "text": "The formant synth, live in gen~. Double-click it for the code"
    }
   },
   {
    "box": {
     "id": "obj-36",
     "maxclass": "panel",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1100,
      20,
      340,
      560
     ],
     "background": 1,
     "mode": 0,
     "bgcolor": [
      0.86,
      0.87,
      0.84,
      1
     ],
     "rounded": 8,
     "ignoreclick": 1
    }
   },
   {
    "box": {
     "id": "obj-37",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      1120,
      130,
      271,
      22
     ],
     "text": "js still-voice-mouth.js ---stillmouth"
    }
   },
   {
    "box": {
     "id": "obj-38",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1120,
      90,
      82,
      22
     ],
     "text": "r ---mouth"
    }
   },
   {
    "box": {
     "id": "obj-39",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      "signal"
     ],
     "patching_rect": [
      1120,
      180,
      54,
      22
     ],
     "text": "click~"
    }
   },
   {
    "box": {
     "id": "obj-40",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "signal",
      "signal"
     ],
     "patching_rect": [
      1120,
      290,
      200,
      22
     ],
     "text": "gen~",
     "patcher": {
      "fileversion": 1,
      "appversion": {
       "major": 8,
       "minor": 6,
       "revision": 0,
       "architecture": "x64",
       "modernui": 1
      },
      "classnamespace": "dsp.gen",
      "rect": [
       100.0,
       100.0,
       850.0,
       850.0
      ],
      "openinpresentation": 0,
      "default_fontsize": 12.0,
      "default_fontface": 0,
      "default_fontname": "Arial",
      "gridonopen": 1,
      "gridsize": [
       15.0,
       15.0
      ],
      "boxes": [
       {
        "box": {
         "id": "obj-1",
         "maxclass": "newobj",
         "numinlets": 0,
         "numoutlets": 1,
         "outlettype": [
          ""
         ],
         "patching_rect": [
          30,
          10,
          40,
          22
         ],
         "text": "in 1"
        }
       },
       {
        "box": {
         "id": "obj-2",
         "maxclass": "codebox",
         "numinlets": 1,
         "numoutlets": 2,
         "outlettype": [
          "",
          ""
         ],
         "patching_rect": [
          30,
          50,
          760,
          700
         ],
         "code": "// The formant voice: a Klatt-style synth that plays the mouth track made by mouth.js.\r\n// in1: impulse = start the track. out1: voice, out2: 1 while playing. Speed 0 = silent, and it waits where it is.\r\n// Every Param can move at any moment, also in the middle of a word.\r\n// (test/formant.test.js runs this same file in Node, so keep to plain statements: no loops or functions.)\r\nBuffer ctl(\"stillvoice-mouth\");\r\nParam frames(0, min=0);\r\nParam speed(1, min=0, max=4);\r\nParam speak(1, min=0, max=1);\r\nParam volume(0, min=-60, max=12);\r\nParam freeze(0, min=0, max=1);\r\nParam pitch(110, min=20, max=1000);\r\nParam melody(1, min=-3, max=4);\r\nParam formant(1, min=0.3, max=3);\r\nParam breath(0, min=0, max=1);\r\nParam tension(0.5, min=0, max=1);\r\nParam ring(0.5, min=0, max=1);\r\nParam glide(0, min=0, max=1);\r\nHistory pos(0); History playing(0); History env(0); History amp(0); History phase(0); History wob(0); History tilt(0);\r\nHistory sf1(500); History sf2(1500); History sf3(2500); History sp(110); History sf(1);\r\nHistory na1(0); History na2(0); History nb1(0); History nb2(0);\r\nHistory a1(0); History a2(0); History b1(0); History b2(0); History c1(0); History c2(0);\r\nHistory d1(0); History d2(0); History e1(0); History e2(0); History f1(0); History f2(0);\r\n\r\nT = 1 / samplerate;\r\np = pos; on = playing;\r\nif (in1 > 0.5) { p = 0; on = 1; }\r\n\r\n// the mouth, now\r\nmel = peek(ctl, p, 0, interp=\"linear\", boundmode=\"clamp\") * 48;\r\nav = peek(ctl, p, 1, interp=\"linear\", boundmode=\"clamp\");\r\nah = peek(ctl, p, 2, interp=\"linear\", boundmode=\"clamp\");\r\naf = peek(ctl, p, 3, interp=\"linear\", boundmode=\"clamp\");\r\nt1 = peek(ctl, p, 4, interp=\"linear\", boundmode=\"clamp\") * 8000;\r\nt2 = peek(ctl, p, 5, interp=\"linear\", boundmode=\"clamp\") * 8000;\r\nt3 = peek(ctl, p, 6, interp=\"linear\", boundmode=\"clamp\") * 8000;\r\nnas = peek(ctl, p, 7, interp=\"linear\", boundmode=\"clamp\");\r\nff = peek(ctl, p, 8, interp=\"linear\", boundmode=\"clamp\") * 8000;\r\nfw = peek(ctl, p, 9, interp=\"linear\", boundmode=\"clamp\") * 8000;\r\n\r\n// glide: how slowly the mouth reaches its targets, up to about half a second\r\nk = 1 - exp(-T / (0.0005 + 0.5 * glide * glide));\r\ng1 = sf1 + (t1 - sf1) * k;\r\ng2 = sf2 + (t2 - sf2) * k;\r\ng3 = sf3 + (t3 - sf3) * k;\r\nks = 1 - exp(-T / 0.01);\r\nsize = sf + (formant - sf) * ks;\r\n\r\n// throat: a glottal pulse plus breath noise that follows its opening\r\nf0 = sp + (pitch * pow(2, mel * melody / 12) - sp) * (1 - exp(-T / (0.005 + 0.3 * glide * glide)));\r\nw = wob + (noise() - wob) * 0.0008;\r\nph = phase + f0 * (1 + w * 0.6) * T;\r\nph = ph - floor(ph);\r\nopen = 0.8 - 0.45 * tension;\r\nt = ph / open;\r\nisopen = t < 1;\r\npulse = isopen * t * (2 - 3 * t);\r\nlp = tilt + (pulse - tilt) * (1 - exp(-6.2831853 * 700 * pow(12, tension) * T));\r\nhiss = noise();\r\nsrc = lp * av * (1 - 0.85 * breath) + hiss * 0.12 * (ah + av * breath * 1.2) * (0.4 + 0.6 * isopen);\r\n\r\n// nose: a pole and a zero that cancel until the velum opens\r\nnpr = exp(-314.159 * T); npb = 2 * npr * cos(6.2831853 * 270 * size * T); npc = -npr * npr;\r\nnzb = 2 * npr * cos(6.2831853 * (270 + 200 * nas) * size * T);\r\nn0 = (src - nzb * na1 - npc * na2) * (1 - npb - npc) / (1 - nzb - npc) + npb * nb1 + npc * nb2;\r\n\r\n// mouth: five resonances in a row. ring narrows them until they sing\r\nbw = pow(8, 1 - 2 * ring);\r\ntop = samplerate * 0.45;\r\nra = exp(-3.14159265 * 70 * bw * T); ba = 2 * ra * cos(6.2831853 * min(g1 * size, top) * T); ca = -ra * ra;\r\nya = (1 - ba - ca) * n0 + ba * a1 + ca * a2;\r\nrb = exp(-3.14159265 * 100 * bw * T); bb = 2 * rb * cos(6.2831853 * min(g2 * size, top) * T); cb = -rb * rb;\r\nyb = (1 - bb - cb) * ya + bb * b1 + cb * b2;\r\nrc = exp(-3.14159265 * 150 * bw * T); bc = 2 * rc * cos(6.2831853 * min(g3 * size, top) * T); cc = -rc * rc;\r\nyc = (1 - bc - cc) * yb + bc * c1 + cc * c2;\r\nrd = exp(-3.14159265 * 250 * bw * T); bd = 2 * rd * cos(6.2831853 * min(3400 * size, top) * T); cd = -rd * rd;\r\nyd = (1 - bd - cd) * yc + bd * d1 + cd * d2;\r\nre = exp(-3.14159265 * 300 * bw * T); be = 2 * re * cos(6.2831853 * min(4300 * size, top) * T); ce = -re * re;\r\nye = (1 - be - ce) * yd + be * e1 + ce * e2;\r\n\r\n// teeth and lips: s, sh, f and the bursts of t, k, p\r\nrf = exp(-3.14159265 * fw * T); th = 6.2831853 * min(ff * sqrt(size), top) * T;\r\nyf = (1 - rf) * sqrt(1 - 2 * rf * cos(2 * th) + rf * rf) * hiss * af + 2 * rf * cos(th) * f1 - rf * rf * f2;\r\n\r\nlevel = env + (on * speak * (speed > 0.001) - env) * (1 - exp(-T / 0.004));\r\nloud = amp + (pow(10, volume / 20) - amp) * (1 - exp(-T / 0.02));\r\nout1 = tanh((ye * 0.45 * pow(bw, 0.4) + yf * 0.45) * 1.2) * level * loud;\r\nout2 = on;\r\n\r\np = p + on * speed * (1 - freeze) * 1000 * T;\r\nif (p >= frames - 1) { on = 0; }\r\npos = p; playing = on; env = level; amp = loud; phase = ph; wob = w; tilt = lp;\r\nsf1 = g1; sf2 = g2; sf3 = g3; sp = f0; sf = size;\r\nna2 = na1; na1 = src; nb2 = nb1; nb1 = n0;\r\na2 = a1; a1 = ya; b2 = b1; b1 = yb; c2 = c1; c1 = yc; d2 = d1; d1 = yd; e2 = e1; e1 = ye; f2 = f1; f1 = yf;\r\n",
         "fontface": 0,
         "fontname": "<Monospaced>",
         "fontsize": 12.0
        }
       },
       {
        "box": {
         "id": "obj-3",
         "maxclass": "newobj",
         "numinlets": 1,
         "numoutlets": 0,
         "outlettype": [],
         "patching_rect": [
          30,
          770,
          47,
          22
         ],
         "text": "out 1"
        }
       },
       {
        "box": {
         "id": "obj-4",
         "maxclass": "newobj",
         "numinlets": 1,
         "numoutlets": 0,
         "outlettype": [],
         "patching_rect": [
          772,
          770,
          47,
          22
         ],
         "text": "out 2"
        }
       }
      ],
      "lines": [
       {
        "patchline": {
         "source": [
          "obj-1",
          0
         ],
         "destination": [
          "obj-2",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-2",
          0
         ],
         "destination": [
          "obj-3",
          0
         ]
        }
       },
       {
        "patchline": {
         "source": [
          "obj-2",
          1
         ],
         "destination": [
          "obj-4",
          0
         ]
        }
       }
      ],
      "dependency_cache": [],
      "autosave": 0
     }
    }
   },
   {
    "box": {
     "id": "obj-41",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1260,
      245,
      82,
      22
     ],
     "text": "r ---synth"
    }
   },
   {
    "box": {
     "id": "obj-42",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "bang",
      "bang"
     ],
     "patching_rect": [
      1302,
      330,
      60,
      22
     ],
     "text": "edge~"
    }
   },
   {
    "box": {
     "id": "obj-43",
     "maxclass": "message",
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1344,
      370,
      40,
      22
     ],
     "text": "done"
    }
   },
   {
    "box": {
     "id": "obj-44",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1344,
      410,
      75,
      22
     ],
     "text": "s ---node"
    }
   },
   {
    "box": {
     "id": "obj-45",
     "maxclass": "newobj",
     "numinlets": 2,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1120,
      430,
      68,
      22
     ],
     "text": "dac~"
    }
   },
   {
    "box": {
     "id": "obj-46",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "float",
      "bang"
     ],
     "patching_rect": [
      1120,
      480,
      205,
      22
     ],
     "text": "buffer~ ---stillmouth 1000 10"
    }
   },
   {
    "box": {
     "id": "obj-47",
     "maxclass": "ezdac~",
     "numinlets": 2,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1380,
      480,
      45,
      45
     ],
     "presentation": 1,
     "presentation_rect": [
      832,
      3,
      18,
      18
     ]
    }
   },
   {
    "box": {
     "id": "obj-48",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      32,
      608,
      1396,
      24
     ],
     "text": "4  Controls",
     "fontsize": 15.0,
     "fontface": 1
    }
   },
   {
    "box": {
     "id": "obj-49",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      32,
      632,
      1396,
      20
     ],
     "text": "One column per dial. The script answers /voice/... OSC here and asks for every value when it starts"
    }
   },
   {
    "box": {
     "id": "obj-50",
     "maxclass": "panel",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      20,
      600,
      1420,
      570
     ],
     "background": 1,
     "mode": 0,
     "bgcolor": [
      0.86,
      0.87,
      0.84,
      1
     ],
     "rounded": 8,
     "ignoreclick": 1
    }
   },
   {
    "box": {
     "id": "obj-51",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      35,
      745,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Mutate",
     "annotation": "How far it strays from what it has heard. 0 = repeats remembered phrases word for word, 1 = only their length is kept.",
     "annotation_name": "Mutate",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Mutate",
       "parameter_shortname": "Mutate",
       "parameter_type": 0,
       "parameter_mmin": 0,
       "parameter_mmax": 1,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        0.35
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      386,
      24,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-52",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      35,
      670,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-53",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      35,
      705,
      96,
      22
     ],
     "text": "route mutate"
    }
   },
   {
    "box": {
     "id": "obj-54",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      35,
      810,
      110,
      22
     ],
     "text": "prepend mutate"
    }
   },
   {
    "box": {
     "id": "obj-55",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      35,
      845,
      82,
      22
     ],
     "text": "s ---param"
    }
   },
   {
    "box": {
     "id": "obj-56",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      163,
      745,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Temp",
     "annotation": "Randomness of letter choice. Low = real words it has learned, high = babble.",
     "annotation_name": "Temp",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Temp",
       "parameter_shortname": "Temp",
       "parameter_type": 0,
       "parameter_mmin": 0.02,
       "parameter_mmax": 0.3,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        0.05
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      430,
      24,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-57",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      163,
      670,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-58",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      163,
      705,
      82,
      22
     ],
     "text": "route temp"
    }
   },
   {
    "box": {
     "id": "obj-59",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      163,
      810,
      96,
      22
     ],
     "text": "prepend temp"
    }
   },
   {
    "box": {
     "id": "obj-60",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      163,
      845,
      82,
      22
     ],
     "text": "s ---param"
    }
   },
   {
    "box": {
     "id": "obj-61",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      291,
      745,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Disturb",
     "annotation": "How hard the sound in the room (level, brightness, onsets) shakes the reservoir. Loud moments mutate more.",
     "annotation_name": "Disturb",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Disturb",
       "parameter_shortname": "Disturb",
       "parameter_type": 0,
       "parameter_mmin": 0,
       "parameter_mmax": 1.5,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        0.25
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      474,
      24,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-62",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      291,
      670,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-63",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      291,
      705,
      103,
      22
     ],
     "text": "route disturb"
    }
   },
   {
    "box": {
     "id": "obj-64",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      291,
      810,
      117,
      22
     ],
     "text": "prepend disturb"
    }
   },
   {
    "box": {
     "id": "obj-65",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      291,
      845,
      82,
      22
     ],
     "text": "s ---param"
    }
   },
   {
    "box": {
     "id": "obj-66",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      419,
      745,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Chaos",
     "annotation": "How much loudness raises the temperature.",
     "annotation_name": "Chaos",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Chaos",
       "parameter_shortname": "Chaos",
       "parameter_type": 0,
       "parameter_mmin": 0,
       "parameter_mmax": 0.4,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        0.12
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      518,
      24,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-67",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      419,
      670,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-68",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      419,
      705,
      89,
      22
     ],
     "text": "route chaos"
    }
   },
   {
    "box": {
     "id": "obj-69",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      419,
      810,
      103,
      22
     ],
     "text": "prepend chaos"
    }
   },
   {
    "box": {
     "id": "obj-70",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      419,
      845,
      82,
      22
     ],
     "text": "s ---param"
    }
   },
   {
    "box": {
     "id": "obj-71",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      547,
      745,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Feedback",
     "annotation": "Spectral radius. Below 1 echoes fade, above 1 the reservoir sustains itself.",
     "annotation_name": "Feedback",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Feedback",
       "parameter_shortname": "Feedback",
       "parameter_type": 0,
       "parameter_mmin": 0.5,
       "parameter_mmax": 1.4,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        0.95
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      386,
      86,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-72",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      547,
      670,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-73",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      547,
      705,
      110,
      22
     ],
     "text": "route feedback"
    }
   },
   {
    "box": {
     "id": "obj-74",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      547,
      810,
      124,
      22
     ],
     "text": "prepend feedback"
    }
   },
   {
    "box": {
     "id": "obj-75",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      547,
      845,
      82,
      22
     ],
     "text": "s ---param"
    }
   },
   {
    "box": {
     "id": "obj-76",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      675,
      745,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Leak",
     "annotation": "Low = slow, geological. High = nervous, quick.",
     "annotation_name": "Leak",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Leak",
       "parameter_shortname": "Leak",
       "parameter_type": 0,
       "parameter_mmin": 0.05,
       "parameter_mmax": 1,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        0.6
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      430,
      86,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-77",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      675,
      670,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-78",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      675,
      705,
      82,
      22
     ],
     "text": "route leak"
    }
   },
   {
    "box": {
     "id": "obj-79",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      675,
      810,
      96,
      22
     ],
     "text": "prepend leak"
    }
   },
   {
    "box": {
     "id": "obj-80",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      675,
      845,
      82,
      22
     ],
     "text": "s ---param"
    }
   },
   {
    "box": {
     "id": "obj-81",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      803,
      745,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Learn",
     "annotation": "How strongly each phrase is learned, from now on. 0 = it learns nothing from people, 1 = it mostly repeats people.",
     "annotation_name": "Learn",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Learn",
       "parameter_shortname": "Learn",
       "parameter_type": 0,
       "parameter_mmin": 0,
       "parameter_mmax": 1,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        0.6
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      474,
      86,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-82",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      803,
      670,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-83",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      803,
      705,
      89,
      22
     ],
     "text": "route learn"
    }
   },
   {
    "box": {
     "id": "obj-84",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      803,
      810,
      103,
      22
     ],
     "text": "prepend learn"
    }
   },
   {
    "box": {
     "id": "obj-85",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      803,
      845,
      82,
      22
     ],
     "text": "s ---param"
    }
   },
   {
    "box": {
     "id": "obj-86",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      931,
      745,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Forget",
     "annotation": "How much of everything older fades each time a phrase is learned.",
     "annotation_name": "Forget",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Forget",
       "parameter_shortname": "Forget",
       "parameter_type": 0,
       "parameter_mmin": 0,
       "parameter_mmax": 0.5,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        0.05
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      518,
      86,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-87",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      931,
      670,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-88",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      931,
      705,
      96,
      22
     ],
     "text": "route forget"
    }
   },
   {
    "box": {
     "id": "obj-89",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      931,
      810,
      110,
      22
     ],
     "text": "prepend forget"
    }
   },
   {
    "box": {
     "id": "obj-90",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      931,
      845,
      82,
      22
     ],
     "text": "s ---param"
    }
   },
   {
    "box": {
     "id": "obj-91",
     "maxclass": "live.text",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      1059,
      760,
      118,
      18
     ],
     "parameter_enable": 1,
     "varname": "Listen",
     "annotation": "Transcribe the audio input and learn from it.",
     "annotation_name": "Listen",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Listen",
       "parameter_shortname": "Listen",
       "parameter_type": 2,
       "parameter_mmin": 0,
       "parameter_mmax": 1,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        1
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0,
       "parameter_enum": [
        "off",
        "on"
       ]
      }
     },
     "text": "Listen",
     "texton": "Listen",
     "mode": 1,
     "presentation": 1,
     "presentation_rect": [
      8,
      30,
      118,
      18
     ]
    }
   },
   {
    "box": {
     "id": "obj-92",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1059,
      670,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-93",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      1059,
      705,
      96,
      22
     ],
     "text": "route listen"
    }
   },
   {
    "box": {
     "id": "obj-94",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1059,
      810,
      110,
      22
     ],
     "text": "prepend listen"
    }
   },
   {
    "box": {
     "id": "obj-95",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1059,
      845,
      82,
      22
     ],
     "text": "s ---param"
    }
   },
   {
    "box": {
     "id": "obj-96",
     "maxclass": "live.text",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      1187,
      760,
      118,
      18
     ],
     "parameter_enable": 1,
     "varname": "Hear self",
     "annotation": "Keep listening while speaking. Off = it only listens while it is silent, for example at Speed 0.",
     "annotation_name": "Hear self",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Hear self",
       "parameter_shortname": "Hear self",
       "parameter_type": 2,
       "parameter_mmin": 0,
       "parameter_mmax": 1,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        1
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0,
       "parameter_enum": [
        "off",
        "on"
       ]
      }
     },
     "text": "Hear self",
     "texton": "Hear self",
     "mode": 1,
     "presentation": 1,
     "presentation_rect": [
      8,
      52,
      118,
      18
     ]
    }
   },
   {
    "box": {
     "id": "obj-97",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1187,
      670,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-98",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      1187,
      705,
      110,
      22
     ],
     "text": "route hearself"
    }
   },
   {
    "box": {
     "id": "obj-99",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1187,
      810,
      124,
      22
     ],
     "text": "prepend hearself"
    }
   },
   {
    "box": {
     "id": "obj-100",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1187,
      845,
      82,
      22
     ],
     "text": "s ---param"
    }
   },
   {
    "box": {
     "id": "obj-101",
     "maxclass": "live.text",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      35,
      1010,
      86,
      18
     ],
     "parameter_enable": 1,
     "varname": "Speak",
     "annotation": "Off = silent, the text carries on.",
     "annotation_name": "Speak",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Speak",
       "parameter_shortname": "Speak",
       "parameter_type": 2,
       "parameter_mmin": 0,
       "parameter_mmax": 1,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        1
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0,
       "parameter_enum": [
        "off",
        "on"
       ]
      }
     },
     "text": "Speak",
     "texton": "Speak",
     "mode": 1,
     "presentation": 1,
     "presentation_rect": [
      764,
      30,
      86,
      18
     ]
    }
   },
   {
    "box": {
     "id": "obj-102",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      35,
      920,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-103",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      35,
      955,
      89,
      22
     ],
     "text": "route speak"
    }
   },
   {
    "box": {
     "id": "obj-104",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      35,
      1060,
      103,
      22
     ],
     "text": "prepend speak"
    }
   },
   {
    "box": {
     "id": "obj-105",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      35,
      1095,
      82,
      22
     ],
     "text": "s ---synth"
    }
   },
   {
    "box": {
     "id": "obj-106",
     "maxclass": "live.text",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      163,
      1010,
      86,
      18
     ],
     "parameter_enable": 1,
     "varname": "Freeze",
     "annotation": "Hold the formant voice where it is, mid-vowel. New phrases wait.",
     "annotation_name": "Freeze",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Freeze",
       "parameter_shortname": "Freeze",
       "parameter_type": 2,
       "parameter_mmin": 0,
       "parameter_mmax": 1,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        0
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0,
       "parameter_enum": [
        "off",
        "on"
       ]
      }
     },
     "text": "Freeze",
     "texton": "Freeze",
     "mode": 1,
     "presentation": 1,
     "presentation_rect": [
      764,
      52,
      86,
      18
     ]
    }
   },
   {
    "box": {
     "id": "obj-107",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      163,
      920,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-108",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      163,
      955,
      96,
      22
     ],
     "text": "route freeze"
    }
   },
   {
    "box": {
     "id": "obj-109",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      163,
      1060,
      110,
      22
     ],
     "text": "prepend freeze"
    }
   },
   {
    "box": {
     "id": "obj-110",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      163,
      1095,
      82,
      22
     ],
     "text": "s ---synth"
    }
   },
   {
    "box": {
     "id": "obj-111",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      291,
      995,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Volume",
     "annotation": "Loudness of the voice.",
     "annotation_name": "Volume",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Volume",
       "parameter_shortname": "Volume",
       "parameter_type": 0,
       "parameter_mmin": -60,
       "parameter_mmax": 6,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        0
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 4,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      764,
      86,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-112",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      291,
      920,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-113",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      291,
      955,
      96,
      22
     ],
     "text": "route volume"
    }
   },
   {
    "box": {
     "id": "obj-114",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      291,
      1060,
      110,
      22
     ],
     "text": "prepend volume"
    }
   },
   {
    "box": {
     "id": "obj-115",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      291,
      1095,
      82,
      22
     ],
     "text": "s ---synth"
    }
   },
   {
    "box": {
     "id": "obj-116",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      419,
      995,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Speed",
     "annotation": "How fast it talks, also mid-word. 0 = no speech and no text.",
     "annotation_name": "Speed",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Speed",
       "parameter_shortname": "Speed",
       "parameter_type": 0,
       "parameter_mmin": 0,
       "parameter_mmax": 2,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        1
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      580,
      24,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-117",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      419,
      920,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-118",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      419,
      955,
      89,
      22
     ],
     "text": "route speed"
    }
   },
   {
    "box": {
     "id": "obj-119",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      419,
      1060,
      103,
      22
     ],
     "text": "prepend speed"
    }
   },
   {
    "box": {
     "id": "obj-120",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      419,
      1095,
      82,
      22
     ],
     "text": "s ---synth"
    }
   },
   {
    "box": {
     "id": "obj-121",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      547,
      995,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Pitch",
     "annotation": "Base pitch of the formant voice.",
     "annotation_name": "Pitch",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Pitch",
       "parameter_shortname": "Pitch",
       "parameter_type": 0,
       "parameter_mmin": 30,
       "parameter_mmax": 800,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        110
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 3,
       "parameter_exponent": 3.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      624,
      24,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-122",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      547,
      920,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-123",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      547,
      955,
      89,
      22
     ],
     "text": "route pitch"
    }
   },
   {
    "box": {
     "id": "obj-124",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      547,
      1060,
      103,
      22
     ],
     "text": "prepend pitch"
    }
   },
   {
    "box": {
     "id": "obj-125",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      547,
      1095,
      82,
      22
     ],
     "text": "s ---synth"
    }
   },
   {
    "box": {
     "id": "obj-126",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      675,
      995,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Melody",
     "annotation": "Depth of the spoken melody. 0 = monotone, below 0 = upside down.",
     "annotation_name": "Melody",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Melody",
       "parameter_shortname": "Melody",
       "parameter_type": 0,
       "parameter_mmin": -2,
       "parameter_mmax": 4,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        1
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      668,
      24,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-127",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      675,
      920,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-128",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      675,
      955,
      96,
      22
     ],
     "text": "route melody"
    }
   },
   {
    "box": {
     "id": "obj-129",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      675,
      1060,
      110,
      22
     ],
     "text": "prepend melody"
    }
   },
   {
    "box": {
     "id": "obj-130",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      675,
      1095,
      82,
      22
     ],
     "text": "s ---synth"
    }
   },
   {
    "box": {
     "id": "obj-131",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      803,
      995,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Formant",
     "annotation": "Size of the head. Low = giant, high = insect.",
     "annotation_name": "Formant",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Formant",
       "parameter_shortname": "Formant",
       "parameter_type": 0,
       "parameter_mmin": 0.4,
       "parameter_mmax": 2.5,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        1
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 2.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      712,
      24,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-132",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      803,
      920,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-133",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      803,
      955,
      103,
      22
     ],
     "text": "route formant"
    }
   },
   {
    "box": {
     "id": "obj-134",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      803,
      1060,
      117,
      22
     ],
     "text": "prepend formant"
    }
   },
   {
    "box": {
     "id": "obj-135",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      803,
      1095,
      82,
      22
     ],
     "text": "s ---synth"
    }
   },
   {
    "box": {
     "id": "obj-136",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      931,
      995,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Breath",
     "annotation": "From voice to whisper.",
     "annotation_name": "Breath",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Breath",
       "parameter_shortname": "Breath",
       "parameter_type": 0,
       "parameter_mmin": 0,
       "parameter_mmax": 1,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        0
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      580,
      86,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-137",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      931,
      920,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-138",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      931,
      955,
      96,
      22
     ],
     "text": "route breath"
    }
   },
   {
    "box": {
     "id": "obj-139",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      931,
      1060,
      110,
      22
     ],
     "text": "prepend breath"
    }
   },
   {
    "box": {
     "id": "obj-140",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      931,
      1095,
      82,
      22
     ],
     "text": "s ---synth"
    }
   },
   {
    "box": {
     "id": "obj-141",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      1059,
      995,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Tension",
     "annotation": "Vocal cords. Low = soft and dull, high = pressed and buzzing.",
     "annotation_name": "Tension",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Tension",
       "parameter_shortname": "Tension",
       "parameter_type": 0,
       "parameter_mmin": 0,
       "parameter_mmax": 1,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        0.5
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      624,
      86,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-142",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1059,
      920,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-143",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      1059,
      955,
      103,
      22
     ],
     "text": "route tension"
    }
   },
   {
    "box": {
     "id": "obj-144",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1059,
      1060,
      117,
      22
     ],
     "text": "prepend tension"
    }
   },
   {
    "box": {
     "id": "obj-145",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1059,
      1095,
      82,
      22
     ],
     "text": "s ---synth"
    }
   },
   {
    "box": {
     "id": "obj-146",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      1187,
      995,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Ring",
     "annotation": "How long the mouth resonates. Low = muffled, high = the formants whistle.",
     "annotation_name": "Ring",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Ring",
       "parameter_shortname": "Ring",
       "parameter_type": 0,
       "parameter_mmin": 0,
       "parameter_mmax": 1,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        0.5
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      668,
      86,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-147",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1187,
      920,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-148",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      1187,
      955,
      82,
      22
     ],
     "text": "route ring"
    }
   },
   {
    "box": {
     "id": "obj-149",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1187,
      1060,
      96,
      22
     ],
     "text": "prepend ring"
    }
   },
   {
    "box": {
     "id": "obj-150",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1187,
      1095,
      82,
      22
     ],
     "text": "s ---synth"
    }
   },
   {
    "box": {
     "id": "obj-151",
     "maxclass": "live.dial",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      1315,
      995,
      44,
      48
     ],
     "parameter_enable": 1,
     "varname": "Glide",
     "annotation": "How lazily mouth and pitch move. High = words melt into each other.",
     "annotation_name": "Glide",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Glide",
       "parameter_shortname": "Glide",
       "parameter_type": 0,
       "parameter_mmin": 0,
       "parameter_mmax": 1,
       "parameter_initial_enable": 1,
       "parameter_initial": [
        0
       ],
       "parameter_modmode": 0,
       "parameter_unitstyle": 1,
       "parameter_exponent": 1.0
      }
     },
     "presentation": 1,
     "presentation_rect": [
      712,
      86,
      44,
      48
     ]
    }
   },
   {
    "box": {
     "id": "obj-152",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1315,
      920,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-153",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      1315,
      955,
      89,
      22
     ],
     "text": "route glide"
    }
   },
   {
    "box": {
     "id": "obj-154",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1315,
      1060,
      103,
      22
     ],
     "text": "prepend glide"
    }
   },
   {
    "box": {
     "id": "obj-155",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1315,
      1095,
      82,
      22
     ],
     "text": "s ---synth"
    }
   },
   {
    "box": {
     "id": "obj-156",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      32,
      1198,
      766,
      24
     ],
     "text": "5  Text",
     "fontsize": 15.0,
     "fontface": 1
    }
   },
   {
    "box": {
     "id": "obj-157",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      32,
      1222,
      766,
      20
     ],
     "text": "What it heard, what it says, and a box to type in"
    }
   },
   {
    "box": {
     "id": "obj-158",
     "maxclass": "panel",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      20,
      1190,
      790,
      250
     ],
     "background": 1,
     "mode": 0,
     "bgcolor": [
      0.86,
      0.87,
      0.84,
      1
     ],
     "rounded": 8,
     "ignoreclick": 1
    }
   },
   {
    "box": {
     "id": "obj-159",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      40,
      1340,
      190,
      54
     ],
     "text": "",
     "linecount": 3,
     "fontsize": 10.5,
     "bgcolor": [
      0.93,
      0.94,
      0.92,
      1
     ],
     "textcolor": [
      0.1,
      0.1,
      0.1,
      1
     ],
     "presentation": 1,
     "presentation_rect": [
      150,
      24,
      222,
      38
     ]
    }
   },
   {
    "box": {
     "id": "obj-160",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      40,
      1260,
      82,
      22
     ],
     "text": "r ---heard"
    }
   },
   {
    "box": {
     "id": "obj-161",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      40,
      1300,
      89,
      22
     ],
     "text": "prepend set"
    }
   },
   {
    "box": {
     "id": "obj-162",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      240,
      1340,
      190,
      54
     ],
     "text": "",
     "linecount": 3,
     "fontsize": 10.5,
     "bgcolor": [
      0.93,
      0.94,
      0.92,
      1
     ],
     "textcolor": [
      0.75,
      0.16,
      0.08,
      1
     ],
     "presentation": 1,
     "presentation_rect": [
      150,
      82,
      222,
      54
     ]
    }
   },
   {
    "box": {
     "id": "obj-163",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      240,
      1260,
      75,
      22
     ],
     "text": "r ---said"
    }
   },
   {
    "box": {
     "id": "obj-164",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      240,
      1300,
      89,
      22
     ],
     "text": "prepend set"
    }
   },
   {
    "box": {
     "id": "obj-165",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      440,
      1260,
      89,
      22
     ],
     "text": "r ---status"
    }
   },
   {
    "box": {
     "id": "obj-166",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      440,
      1300,
      89,
      22
     ],
     "text": "prepend set"
    }
   },
   {
    "box": {
     "id": "obj-167",
     "maxclass": "live.comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      440,
      1340,
      160,
      16
     ],
     "text": "starting…",
     "textjustification": 0,
     "fontsize": 10.0,
     "fontface": 0,
     "presentation": 1,
     "presentation_rect": [
      386,
      148,
      464,
      16
     ]
    }
   },
   {
    "box": {
     "id": "obj-168",
     "maxclass": "textedit",
     "numinlets": 1,
     "numoutlets": 4,
     "outlettype": [
      "",
      "int",
      "",
      ""
     ],
     "patching_rect": [
      620,
      1260,
      168,
      20
     ],
     "text": "type here + Enter",
     "keymode": 1,
     "fontsize": 10.5,
     "lines": 1,
     "parameter_enable": 0,
     "presentation": 1,
     "presentation_rect": [
      150,
      142,
      222,
      20
     ]
    }
   },
   {
    "box": {
     "id": "obj-169",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      620,
      1300,
      82,
      22
     ],
     "text": "route text"
    }
   },
   {
    "box": {
     "id": "obj-170",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      620,
      1340,
      96,
      22
     ],
     "text": "prepend text"
    }
   },
   {
    "box": {
     "id": "obj-171",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      620,
      1380,
      75,
      22
     ],
     "text": "s ---node"
    }
   },
   {
    "box": {
     "id": "obj-172",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      842,
      1198,
      306,
      24
     ],
     "text": "6  Buttons",
     "fontsize": 15.0,
     "fontface": 1
    }
   },
   {
    "box": {
     "id": "obj-173",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      842,
      1222,
      306,
      20
     ],
     "text": "Messages to the script"
    }
   },
   {
    "box": {
     "id": "obj-174",
     "maxclass": "panel",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      830,
      1190,
      330,
      250
     ],
     "background": 1,
     "mode": 0,
     "bgcolor": [
      0.86,
      0.87,
      0.84,
      1
     ],
     "rounded": 8,
     "ignoreclick": 1
    }
   },
   {
    "box": {
     "id": "obj-175",
     "maxclass": "live.text",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      840,
      1260,
      100,
      18
     ],
     "text": "Relearn",
     "texton": "Relearn",
     "mode": 0,
     "parameter_enable": 1,
     "varname": "Relearn",
     "annotation": "Rebuild the memory at the current Feedback and Leak.",
     "annotation_name": "Relearn",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Relearn",
       "parameter_shortname": "Relearn",
       "parameter_type": 2,
       "parameter_mmax": 1,
       "parameter_enum": [
        "off",
        "on"
       ],
       "parameter_modmode": 0,
       "parameter_invisible": 2
      }
     },
     "presentation": 1,
     "presentation_rect": [
      8,
      96,
      118,
      18
     ]
    }
   },
   {
    "box": {
     "id": "obj-176",
     "maxclass": "message",
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      840,
      1300,
      58,
      22
     ],
     "text": "relearn"
    }
   },
   {
    "box": {
     "id": "obj-177",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      840,
      1340,
      75,
      22
     ],
     "text": "s ---node"
    }
   },
   {
    "box": {
     "id": "obj-178",
     "maxclass": "live.text",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      946,
      1260,
      100,
      18
     ],
     "text": "Forget all",
     "texton": "Forget all",
     "mode": 0,
     "parameter_enable": 1,
     "varname": "Reset",
     "annotation": "Empty the memory: the text file and everything it has heard.",
     "annotation_name": "Forget all",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Reset",
       "parameter_shortname": "Forget all",
       "parameter_type": 2,
       "parameter_mmax": 1,
       "parameter_enum": [
        "off",
        "on"
       ],
       "parameter_modmode": 0,
       "parameter_invisible": 2
      }
     },
     "presentation": 1,
     "presentation_rect": [
      8,
      118,
      118,
      18
     ]
    }
   },
   {
    "box": {
     "id": "obj-179",
     "maxclass": "message",
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      946,
      1300,
      46,
      22
     ],
     "text": "reset"
    }
   },
   {
    "box": {
     "id": "obj-180",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      946,
      1340,
      75,
      22
     ],
     "text": "s ---node"
    }
   },
   {
    "box": {
     "id": "obj-181",
     "maxclass": "live.text",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      1052,
      1260,
      100,
      18
     ],
     "text": "Source text…",
     "texton": "Source text…",
     "mode": 0,
     "parameter_enable": 1,
     "varname": "Source",
     "annotation": "Learn from another .txt file.",
     "annotation_name": "Source text…",
     "saved_attribute_attributes": {
      "valueof": {
       "parameter_longname": "Source",
       "parameter_shortname": "Source text…",
       "parameter_type": 2,
       "parameter_mmax": 1,
       "parameter_enum": [
        "off",
        "on"
       ],
       "parameter_modmode": 0,
       "parameter_invisible": 2
      }
     },
     "presentation": 1,
     "presentation_rect": [
      8,
      140,
      118,
      18
     ]
    }
   },
   {
    "box": {
     "id": "obj-182",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      "bang"
     ],
     "patching_rect": [
      1052,
      1300,
      102,
      22
     ],
     "text": "opendialog TEXT"
    }
   },
   {
    "box": {
     "id": "obj-183",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1052,
      1340,
      100,
      22
     ],
     "text": "prepend source"
    }
   },
   {
    "box": {
     "id": "obj-184",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1052,
      1380,
      75,
      22
     ],
     "text": "s ---node"
    }
   },
   {
    "box": {
     "id": "obj-185",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1187,
      1198,
      241,
      24
     ],
     "text": "7  OSC",
     "fontsize": 15.0,
     "fontface": 1
    }
   },
   {
    "box": {
     "id": "obj-186",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1187,
      1222,
      241,
      20
     ],
     "text": "The script asks for the ports. 0 = off"
    }
   },
   {
    "box": {
     "id": "obj-187",
     "maxclass": "panel",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1175,
      1190,
      265,
      250
     ],
     "background": 1,
     "mode": 0,
     "bgcolor": [
      0.86,
      0.87,
      0.84,
      1
     ],
     "rounded": 8,
     "ignoreclick": 1
    }
   },
   {
    "box": {
     "id": "obj-188",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1187,
      1260,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-189",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      1187,
      1295,
      75,
      22
     ],
     "text": "route osc"
    }
   },
   {
    "box": {
     "id": "obj-190",
     "maxclass": "message",
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1187,
      1330,
      76,
      22
     ],
     "text": "oscin 9020"
    }
   },
   {
    "box": {
     "id": "obj-191",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1187,
      1370,
      75,
      22
     ],
     "text": "s ---node"
    }
   },
   {
    "box": {
     "id": "obj-192",
     "maxclass": "newobj",
     "numinlets": 0,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1285,
      1260,
      61,
      22
     ],
     "text": "r ---ui"
    }
   },
   {
    "box": {
     "id": "obj-193",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "outlettype": [
      "",
      ""
     ],
     "patching_rect": [
      1285,
      1295,
      75,
      22
     ],
     "text": "route osc"
    }
   },
   {
    "box": {
     "id": "obj-194",
     "maxclass": "message",
     "numinlets": 2,
     "numoutlets": 1,
     "outlettype": [
      ""
     ],
     "patching_rect": [
      1285,
      1330,
      142,
      22
     ],
     "text": "oscout 127.0.0.1 9021"
    }
   },
   {
    "box": {
     "id": "obj-195",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      1285,
      1370,
      75,
      22
     ],
     "text": "s ---node"
    }
   },
   {
    "box": {
     "id": "obj-196",
     "maxclass": "live.comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      40,
      1460,
      90,
      18
     ],
     "text": "still, voice",
     "textjustification": 0,
     "fontsize": 11.0,
     "fontface": 1,
     "presentation": 1,
     "presentation_rect": [
      8,
      6,
      90,
      18
     ]
    }
   },
   {
    "box": {
     "id": "obj-197",
     "maxclass": "live.comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      150,
      1460,
      60,
      16
     ],
     "text": "Heard",
     "textjustification": 0,
     "fontsize": 10.0,
     "fontface": 0,
     "presentation": 1,
     "presentation_rect": [
      150,
      8,
      60,
      16
     ]
    }
   },
   {
    "box": {
     "id": "obj-198",
     "maxclass": "live.comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      260,
      1460,
      60,
      16
     ],
     "text": "Said",
     "textjustification": 0,
     "fontsize": 10.0,
     "fontface": 0,
     "presentation": 1,
     "presentation_rect": [
      150,
      66,
      60,
      16
     ]
    }
   },
   {
    "box": {
     "id": "obj-199",
     "maxclass": "live.comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      370,
      1460,
      80,
      16
     ],
     "text": "Memory",
     "textjustification": 0,
     "fontsize": 10.0,
     "fontface": 1,
     "presentation": 1,
     "presentation_rect": [
      386,
      5,
      80,
      16
     ]
    }
   },
   {
    "box": {
     "id": "obj-200",
     "maxclass": "live.comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      480,
      1460,
      80,
      16
     ],
     "text": "Voice",
     "textjustification": 0,
     "fontsize": 10.0,
     "fontface": 1,
     "presentation": 1,
     "presentation_rect": [
      580,
      5,
      80,
      16
     ]
    }
   },
   {
    "box": {
     "id": "obj-201",
     "maxclass": "live.comment",
     "numinlets": 1,
     "numoutlets": 0,
     "outlettype": [],
     "patching_rect": [
      590,
      1460,
      66,
      16
     ],
     "text": "audio on/off",
     "textjustification": 0,
     "fontsize": 10.0,
     "fontface": 0,
     "presentation": 1,
     "presentation_rect": [
      764,
      5,
      66,
      16
     ]
    }
   }
  ],
  "lines": [
   {
    "patchline": {
     "source": [
      "obj-4",
      0
     ],
     "destination": [
      "obj-6",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-6",
      0
     ],
     "destination": [
      "obj-7",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-11",
      0
     ],
     "destination": [
      "obj-10",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-6",
      0
     ],
     "destination": [
      "obj-8",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-8",
      0
     ],
     "destination": [
      "obj-9",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-9",
      0
     ],
     "destination": [
      "obj-10",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-10",
      0
     ],
     "destination": [
      "obj-12",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-12",
      0
     ],
     "destination": [
      "obj-13",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-13",
      0
     ],
     "destination": [
      "obj-14",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-20",
      0
     ],
     "destination": [
      "obj-21",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-21",
      0
     ],
     "destination": [
      "obj-19",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-23",
      0
     ],
     "destination": [
      "obj-22",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-24",
      0
     ],
     "destination": [
      "obj-22",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-22",
      0
     ],
     "destination": [
      "obj-19",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-25",
      0
     ],
     "destination": [
      "obj-19",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-19",
      0
     ],
     "destination": [
      "obj-26",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-26",
      0
     ],
     "destination": [
      "obj-27",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-27",
      0
     ],
     "destination": [
      "obj-28",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-27",
      1
     ],
     "destination": [
      "obj-29",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-27",
      2
     ],
     "destination": [
      "obj-29",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-27",
      3
     ],
     "destination": [
      "obj-30",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-27",
      4
     ],
     "destination": [
      "obj-31",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-27",
      5
     ],
     "destination": [
      "obj-32",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-27",
      6
     ],
     "destination": [
      "obj-33",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-38",
      0
     ],
     "destination": [
      "obj-37",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-37",
      0
     ],
     "destination": [
      "obj-39",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-39",
      0
     ],
     "destination": [
      "obj-40",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-37",
      1
     ],
     "destination": [
      "obj-40",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-41",
      0
     ],
     "destination": [
      "obj-40",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-40",
      1
     ],
     "destination": [
      "obj-42",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-42",
      1
     ],
     "destination": [
      "obj-43",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-43",
      0
     ],
     "destination": [
      "obj-44",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-40",
      0
     ],
     "destination": [
      "obj-45",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-40",
      0
     ],
     "destination": [
      "obj-45",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-52",
      0
     ],
     "destination": [
      "obj-53",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-53",
      0
     ],
     "destination": [
      "obj-51",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-51",
      0
     ],
     "destination": [
      "obj-54",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-54",
      0
     ],
     "destination": [
      "obj-55",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-57",
      0
     ],
     "destination": [
      "obj-58",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-58",
      0
     ],
     "destination": [
      "obj-56",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-56",
      0
     ],
     "destination": [
      "obj-59",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-59",
      0
     ],
     "destination": [
      "obj-60",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-62",
      0
     ],
     "destination": [
      "obj-63",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-63",
      0
     ],
     "destination": [
      "obj-61",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-61",
      0
     ],
     "destination": [
      "obj-64",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-64",
      0
     ],
     "destination": [
      "obj-65",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-67",
      0
     ],
     "destination": [
      "obj-68",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-68",
      0
     ],
     "destination": [
      "obj-66",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-66",
      0
     ],
     "destination": [
      "obj-69",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-69",
      0
     ],
     "destination": [
      "obj-70",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-72",
      0
     ],
     "destination": [
      "obj-73",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-73",
      0
     ],
     "destination": [
      "obj-71",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-71",
      0
     ],
     "destination": [
      "obj-74",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-74",
      0
     ],
     "destination": [
      "obj-75",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-77",
      0
     ],
     "destination": [
      "obj-78",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-78",
      0
     ],
     "destination": [
      "obj-76",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-76",
      0
     ],
     "destination": [
      "obj-79",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-79",
      0
     ],
     "destination": [
      "obj-80",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-82",
      0
     ],
     "destination": [
      "obj-83",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-83",
      0
     ],
     "destination": [
      "obj-81",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-81",
      0
     ],
     "destination": [
      "obj-84",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-84",
      0
     ],
     "destination": [
      "obj-85",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-87",
      0
     ],
     "destination": [
      "obj-88",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-88",
      0
     ],
     "destination": [
      "obj-86",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-86",
      0
     ],
     "destination": [
      "obj-89",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-89",
      0
     ],
     "destination": [
      "obj-90",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-92",
      0
     ],
     "destination": [
      "obj-93",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-93",
      0
     ],
     "destination": [
      "obj-91",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-91",
      0
     ],
     "destination": [
      "obj-94",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-94",
      0
     ],
     "destination": [
      "obj-95",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-97",
      0
     ],
     "destination": [
      "obj-98",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-98",
      0
     ],
     "destination": [
      "obj-96",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-96",
      0
     ],
     "destination": [
      "obj-99",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-99",
      0
     ],
     "destination": [
      "obj-100",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-102",
      0
     ],
     "destination": [
      "obj-103",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-103",
      0
     ],
     "destination": [
      "obj-101",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-101",
      0
     ],
     "destination": [
      "obj-104",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-104",
      0
     ],
     "destination": [
      "obj-105",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-107",
      0
     ],
     "destination": [
      "obj-108",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-108",
      0
     ],
     "destination": [
      "obj-106",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-106",
      0
     ],
     "destination": [
      "obj-109",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-109",
      0
     ],
     "destination": [
      "obj-110",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-112",
      0
     ],
     "destination": [
      "obj-113",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-113",
      0
     ],
     "destination": [
      "obj-111",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-111",
      0
     ],
     "destination": [
      "obj-114",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-114",
      0
     ],
     "destination": [
      "obj-115",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-117",
      0
     ],
     "destination": [
      "obj-118",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-118",
      0
     ],
     "destination": [
      "obj-116",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-116",
      0
     ],
     "destination": [
      "obj-119",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-119",
      0
     ],
     "destination": [
      "obj-120",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-122",
      0
     ],
     "destination": [
      "obj-123",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-123",
      0
     ],
     "destination": [
      "obj-121",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-121",
      0
     ],
     "destination": [
      "obj-124",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-124",
      0
     ],
     "destination": [
      "obj-125",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-127",
      0
     ],
     "destination": [
      "obj-128",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-128",
      0
     ],
     "destination": [
      "obj-126",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-126",
      0
     ],
     "destination": [
      "obj-129",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-129",
      0
     ],
     "destination": [
      "obj-130",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-132",
      0
     ],
     "destination": [
      "obj-133",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-133",
      0
     ],
     "destination": [
      "obj-131",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-131",
      0
     ],
     "destination": [
      "obj-134",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-134",
      0
     ],
     "destination": [
      "obj-135",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-137",
      0
     ],
     "destination": [
      "obj-138",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-138",
      0
     ],
     "destination": [
      "obj-136",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-136",
      0
     ],
     "destination": [
      "obj-139",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-139",
      0
     ],
     "destination": [
      "obj-140",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-142",
      0
     ],
     "destination": [
      "obj-143",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-143",
      0
     ],
     "destination": [
      "obj-141",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-141",
      0
     ],
     "destination": [
      "obj-144",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-144",
      0
     ],
     "destination": [
      "obj-145",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-147",
      0
     ],
     "destination": [
      "obj-148",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-148",
      0
     ],
     "destination": [
      "obj-146",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-146",
      0
     ],
     "destination": [
      "obj-149",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-149",
      0
     ],
     "destination": [
      "obj-150",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-152",
      0
     ],
     "destination": [
      "obj-153",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-153",
      0
     ],
     "destination": [
      "obj-151",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-151",
      0
     ],
     "destination": [
      "obj-154",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-154",
      0
     ],
     "destination": [
      "obj-155",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-160",
      0
     ],
     "destination": [
      "obj-161",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-161",
      0
     ],
     "destination": [
      "obj-159",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-163",
      0
     ],
     "destination": [
      "obj-164",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-164",
      0
     ],
     "destination": [
      "obj-162",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-165",
      0
     ],
     "destination": [
      "obj-166",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-166",
      0
     ],
     "destination": [
      "obj-167",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-168",
      0
     ],
     "destination": [
      "obj-169",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-169",
      0
     ],
     "destination": [
      "obj-170",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-170",
      0
     ],
     "destination": [
      "obj-171",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-175",
      0
     ],
     "destination": [
      "obj-176",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-176",
      0
     ],
     "destination": [
      "obj-177",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-178",
      0
     ],
     "destination": [
      "obj-179",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-179",
      0
     ],
     "destination": [
      "obj-180",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-181",
      0
     ],
     "destination": [
      "obj-182",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-182",
      0
     ],
     "destination": [
      "obj-183",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-183",
      0
     ],
     "destination": [
      "obj-184",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-188",
      0
     ],
     "destination": [
      "obj-189",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-189",
      0
     ],
     "destination": [
      "obj-190",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-190",
      0
     ],
     "destination": [
      "obj-191",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-192",
      0
     ],
     "destination": [
      "obj-193",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-193",
      0
     ],
     "destination": [
      "obj-194",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-194",
      0
     ],
     "destination": [
      "obj-195",
      0
     ]
    }
   }
  ],
  "dependency_cache": [],
  "autosave": 0
 }
}