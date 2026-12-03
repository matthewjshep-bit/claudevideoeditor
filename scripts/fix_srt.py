import re,sys
s=open(sys.argv[1]).read()
fixes=[(r'\bHermos[iy]\b|\bHermosi\b|\bHormosi\b|\bHermozi\b|\bHer mosey\b|\bAlex or Mosey\b','Hormozi'),(r'\bArnicing\b','Harnessing'),(r'\bRunwear\b|\bRun ?where\b','Runware'),(r'\bNANAPNANAPRO\b|\bNano Banana Pro\b','Nano Banana Pro'),(r'\bClod\b|\bclod\b|\bClawed\b|\bclawed\b|\bQuad\b(?= (connectors|chats|terminals|plus))','Claude'),(r'\bquad\b(?= (connectors|chats|terminals|plus))','Claude'),(r'\bgo high level\b','GoHighLevel'),(r'\bChef Flip\b|\bShip Flips\b','Shep Flips'),(r'\bWeevy\b','Weavy'),(r'\bfoul\b','fal'),(r'\bWii work\b|\bwe work\b','WeWork')]
for a,b in fixes: s=re.sub(a,b,s)
open(sys.argv[1],'w').write(s); print('fixed',sys.argv[1])
