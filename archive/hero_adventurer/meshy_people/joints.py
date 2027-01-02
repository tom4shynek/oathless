"""What is where on each Meshy model (x and z from grid.py's picture, the left side of the body), and how each person is made up.
sh shoulder, el elbow, wr wrist, kn knuckles, hip, knee, ank ankle; nb where the neck starts, chin; tall = metres from the sole to the top of the bare head, before the game's own scale.
gown = where the skirt ends; legs, foot, skull = made longer / smaller; hold = what is in the left hand; beard = its lowest point; headw = half the width of a big head."""
P = {
 "tor":  dict(sh=(.265,.53), el=(.455,.30), wr=(.590,.085), kn=(.625,-.045), hip=(.13,-.02), knee=(.20,-.45), ank=(.235,-.85), nb=.62, chin=.70, beard=.65, tall=1.90, legs=1.13, foot=.90, skull=.95, hold="hammer"),
 "wren": dict(sh=(.165,.55), el=(.295,.30), wr=(.415,.10), kn=(.440,-.01), hip=(.09,.02), knee=(.10,-.43), ank=(.11,-.84), nb=.60, chin=.69, tall=1.72, gown=-.73, hold="basket"),
 "bram": dict(sh=(.20,.53), el=(.36,.315), wr=(.505,.09), kn=(.548,-.02), hip=(.10,.0), knee=(.15,-.46), ank=(.17,-.82), nb=.60, chin=.70, beard=.58, tall=1.78, hold="stick", bend=5),
 "joan": dict(sh=(.175,.55), el=(.375,.335), wr=(.505,.11), kn=(.545,.01), hip=(.10,.0), knee=(.15,-.46), ank=(.17,-.83), nb=.62, chin=.69, tall=1.76, hold="hammer"),
 "maud": dict(sh=(.19,.56), el=(.355,.31), wr=(.50,.11), kn=(.55,.03), hip=(.09,.02), knee=(.11,-.42), ank=(.14,-.86), nb=.61, chin=.70, tall=1.68, gown=-.82, hold="basket"),
 "fenwick": dict(sh=(.19,.52), el=(.32,.26), wr=(.41,.04), kn=(.445,-.075), hip=(.10,-.02), knee=(.155,-.47), ank=(.18,-.84), nb=.59, chin=.67, beard=.60, tall=1.76, hold="rod", shift=.03, bend=3, skin=(.93, .93, .90), grey=(.56, .688)),
 "edric": dict(sh=(.20,.54), el=(.36,.26), wr=(.455,.075), kn=(.51,-.04), hip=(.09,.0), knee=(.125,-.47), ank=(.15,-.83), nb=.61, chin=.70, tall=1.86, hold="bow"),
 "tansy": dict(sh=(.18,.50), el=(.35,.22), wr=(.44,.05), kn=(.475,-.05), hip=(.08,-.05), knee=(.12,-.46), ank=(.13,-.82), nb=.53, chin=.61, tall=1.84, gown=-.505, skull=.95, hold="wooden_sword"),
 "hobb": dict(sh=(.23,.51), el=(.42,.265), wr=(.58,.05), kn=(.62,-.07), hip=(.13,-.08), knee=(.18,-.50), ank=(.21,-.83), nb=.57, chin=.64, tall=1.74, legs=1.07, skull=.96, hold="lantern"),
 "silas": dict(sh=(.19,.52), el=(.33,.27), wr=(.455,.07), kn=(.52,-.05), hip=(.10,.0), knee=(.13,-.47), ank=(.17,-.83), nb=.60, chin=.66, beard=.61, tall=1.82, hold="lantern"),
 "aldous": dict(sh=(.22,.54), el=(.41,.32), wr=(.54,.11), kn=(.61,.01), hip=(.10,.0), knee=(.165,-.47), ank=(.20,-.84), nb=.62, chin=.69, tall=1.87, hold="sword"),
 "ysolde": dict(sh=(.165,.53), el=(.30,.26), wr=(.42,.05), kn=(.46,-.04), hip=(.08,.02), knee=(.10,-.42), ank=(.09,-.86), nb=.60, chin=.68, tall=1.75, gown=-.80, sheet=.19, hold="lantern"),
 "ingrith": dict(sh=(.18,.54), el=(.33,.315), wr=(.48,.12), kn=(.525,.03), hip=(.09,.0), knee=(.11,-.43), ank=(.125,-.84), nb=.59, chin=.665, tall=1.78, gown=-.775, hold="book"),
 "gideon": dict(sh=(.205,.53), el=(.40,.315), wr=(.55,.13), kn=(.605,.03), hip=(.10,-.03), knee=(.155,-.46), ank=(.17,-.83), nb=.60, chin=.67, tall=1.80, bend=4),
 "rook": dict(sh=(.21,.55), el=(.42,.35), wr=(.575,.17), kn=(.63,.085), hip=(.09,.0), knee=(.135,-.46), ank=(.17,-.83), nb=.60, chin=.69, tall=1.83, hold="dagger"),
 "cuthbert": dict(sh=(.23,.52), el=(.46,.28), wr=(.60,.10), kn=(.655,-.01), hip=(.12,.0), knee=(.16,-.43), ank=(.19,-.86), nb=.58, chin=.63, beard=.56, tall=1.75, gown=-.77, hold="book"),
 "mother_elm": dict(sh=(.16,.52), el=(.355,.30), wr=(.525,.15), kn=(.60,.05), hip=(.08,.04), knee=(.09,-.42), ank=(.10,-.88), nb=.60, chin=.69, tall=1.90, gown=-.95),
 "nan": dict(sh=(.19,.46), el=(.34,.22), wr=(.475,.005), kn=(.51,-.10), hip=(.09,-.04), knee=(.12,-.45), ank=(.16,-.89), nb=.49, chin=.565, tall=1.58, gown=-.845, hold="staff", bend=8),
 "grimble": dict(sh=(.19,.42), el=(.40,.14), wr=(.595,-.12), kn=(.66,-.24), hip=(.11,-.20), knee=(.165,-.52), ank=(.18,-.83), nb=.52, chin=.60, tall=1.12, headw=.24, skin=(1, 1, 1), hold="lamp"),
}
