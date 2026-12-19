exec(open('coupled.py',encoding='utf-8-sig').read().split('h=29.12487157')[0])
print(sim(30.083297,12144.125))
i,h,f,m=sim(30.083297,12144.125)
print(threshold(h,f),pressure(h,14044))
