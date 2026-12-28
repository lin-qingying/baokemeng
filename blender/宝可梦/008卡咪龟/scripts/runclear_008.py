"""Additional room for the moving shoulder/forearm pump, without changing a sole or root keyframe."""
import numpy as np
def runclear(sd,t,i=2):
 assert i==2
 sg=1 if sd=='L' else -1;m=np.cos(float(t)*2*np.pi)
 return np.array([sg*(.044+.008*m),-.026,.001])
