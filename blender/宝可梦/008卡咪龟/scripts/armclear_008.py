"""Approved local offsets and hand angles for the Wartortle short push. The striking palm is not stretched."""
import numpy as np
def armclear(sd,wind,strike,i=2):
 assert i==2
 if sd=='L':return wind*np.array([.032,-.061,.037])+strike*np.array([0,0,0]),[-9*wind+4*strike,-5*wind+4*strike,-52*wind-69*strike]
 return wind*np.array([-.022,-.059,.039])+strike*np.array([-.022,-.018,.025]),[-8*wind+4*strike,4*wind+2*strike,34*wind+38*strike]
