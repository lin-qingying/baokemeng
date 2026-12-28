"""Anatomically permitted rest interfaces are prescribed, not inferred from whatever happens to collide."""
def admissible_pairs():
 pairs=[('Shell','ShellRim'),('Head','Neck'),('Head','Shell'),('Neck','Shell'),('Shell','Tail')]
 for side in 'LR':
  for limb in ['Arm','Leg']:
   for shell in ['Shell','ShellRim']:pairs.append((limb+'.'+side,shell))
  for skin in ['CheekPigment','Ear','Eye','Fang','Naris','UpperLid']:pairs.append((skin+'.'+side,'Head'))
  pairs.append(('Eye.'+side,'UpperLid.'+side))
 return {frozenset(p) for p in pairs}
def verify(zones):
 present={frozenset(k.split('~')) for k in zones}
 expected=admissible_pairs()
 assert present==expected,('unexpected or missing anatomical rest contacts',present-expected,expected-present)
 return True
