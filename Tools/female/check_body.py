"""Front outline of the base against the points measured from the adult figures on the owner's sheets."""
import numpy as np
from female_base import *
# (height, half-width) torso and hips from the torso study; (height, outer, inner) legs from the standing figure
TOR = [(.668,.0529),(.6925,.0572),(.614,.0723),(.5625,.0955),(.528,.1033),(.505,.1035)]; LEGS = [(.442,.0955,.0080),(.407,.0905,.0110),(.335,.0815,.0200),(.292,.0785,.0270),(.263,.0830,.0345),(.2055,.0965,.0370),(.155,.0950,.0405),(.097,.0875,.0470)]
X = np.linspace(0,.24,961); Z = np.linspace(-.17,.18,176)
def span(f): p = np.stack(np.meshgrid(X,[f*T],Z,indexing="ij"),-1)[:,0].astype(np.float32); x = X[np.where((d_trunk(p) < 0).any(1))[0]]; return x.max()/T, x.min()/T
e = [abs(span(f)[0]-w) for f, w in TOR]+[abs(a-b) for f, o, i in LEGS for a, b in zip(span(f),(o,i))]
if __name__ == "__main__": print("average miss %.2f%% of height, worst %.2f%%" % (np.mean(e)*100,np.max(e)*100)); raise SystemExit(int(np.mean(e) > .005))
