"""Mechanical APDL axial overload, return to assembly preload, and shaft-side pressure test."""
import argparse
from pathlib import Path
from build_single_ring import make_deck


def state_output():
    return '''
/POST1
FILE,ring,rst
ALLSEL,ALL
SET,LAST
*GET,NSET,ACTIVE,0,SET,NSET
CMSEL,S,UPPER_TOOL
*GET,UPPER,NODE,0,NUM,MIN
ALLSEL,ALL
*DIM,FORCES,ARRAY,3
*CFOPEN,state,csv
*VWRITE,'idx'
%C,ls,sub,time,gland_u_mm,gland_rf_N,shaft_rf_N,bore_rf_N,seat_rf_N,peq_max,peq_mean,peq_ge002_vol_frac
*DO,II,1,NSET
  ALLSEL,ALL
  SET,,,,,,,II
  *GET,LSNO,ACTIVE,0,SET,LSTP
  *GET,SBNO,ACTIVE,0,SET,SBST
  *GET,TT,ACTIVE,0,SET,TIME
  *GET,GZ,NODE,UPPER,U,Y
  *GET,GR,NODE,UPPER,RF,FY
  *DO,JJ,1,3
    *IF,JJ,EQ,1,THEN
      CMSEL,S,SHAFT_TOOL
    *ELSEIF,JJ,EQ,2,THEN
      CMSEL,S,BORE_TOOL
    *ELSE
      CMSEL,S,LOWER_TOOL
    *ENDIF
    *GET,NC,NODE,0,COUNT
    ND=0
    FYT=0
    *DO,KK,1,NC
      ND=NDNEXT(ND)
      *GET,RFY,NODE,ND,RF,FY
      FYT=FYT+RFY
    *ENDDO
    FORCES(JJ)=FYT
  *ENDDO
  ALLSEL,ALL
  CMSEL,S,PACKING
  ETABLE,ERAS
  ETABLE,PL,NL,EPEQ
  ETABLE,VOL,VOLU
  *GET,NE,ELEM,0,COUNT
  IE=0
  PM=0
  PS=0
  VS=0
  VP=0
  *DO,KK,1,NE
    IE=ELNEXT(IE)
    *GET,PE,ELEM,IE,ETAB,PL
    *GET,VV,ELEM,IE,ETAB,VOL
    PM=MAX(PM,PE)
    PS=PS+PE*VV
    VS=VS+VV
    *IF,PE,GE,0.002,THEN
      VP=VP+VV
    *ENDIF
  *ENDDO
  PMEAN=PS/VS
  PFRAC=VP/VS
  *VWRITE,II,LSNO,SBNO,TT,GZ,GR,FORCES(1),FORCES(2),FORCES(3),PM,PMEAN,PFRAC
  (3(F8.0,','),E15.8,8(',',E15.8))
*ENDDO
*CFCLOS
*CFOPEN,lip,csv
*VWRITE,'idx'
%C,real,elem,slot,node,r0_mm,z0_mm,r_mm,z_mm,p_element_MPa,p_node_MPa,status_node,status_element,ggap_mm,fpp_MPa
*DO,II,1,NSET
  ALLSEL,ALL
  SET,,,,,,,II
  ESEL,S,TYPE,,3
  ESEL,R,REAL,,3,14
  ESEL,U,REAL,,4,9
  ESEL,U,REAL,,12,13
  ETABLE,ERAS
  ETABLE,PMN,SMISC,5
  ETABLE,PNI,SMISC,1
  ETABLE,PNJ,SMISC,2
  ETABLE,STI,NMISC,1
  ETABLE,STJ,NMISC,2
  ETABLE,STE,NMISC,19
  ETABLE,GGI,NMISC,75
  ETABLE,GGJ,NMISC,76
  ETABLE,FPI,NMISC,35
  ETABLE,FPJ,NMISC,36
  *GET,NE,ELEM,0,COUNT
  IE=0
  *DO,JJ,1,NE
    IE=ELNEXT(IE)
    *GET,IR,ELEM,IE,ATTR,REAL
    *GET,PC,ELEM,IE,ETAB,PMN
    *GET,SC,ELEM,IE,ETAB,STE
    *DO,SS,1,3
      *GET,ND,ELEM,IE,NODE,SS
      *IF,ND,LE,0,CYCLE
      NODP=-1
      NODS=-1
      NODG=0
      NODF=-1
      *IF,SS,EQ,1,THEN
        *GET,NODP,ELEM,IE,ETAB,PNI
        *GET,NODS,ELEM,IE,ETAB,STI
        *GET,NODG,ELEM,IE,ETAB,GGI
        *GET,NODF,ELEM,IE,ETAB,FPI
      *ENDIF
      *IF,SS,EQ,2,THEN
        *GET,NODP,ELEM,IE,ETAB,PNJ
        *GET,NODS,ELEM,IE,ETAB,STJ
        *GET,NODG,ELEM,IE,ETAB,GGJ
        *GET,NODF,ELEM,IE,ETAB,FPJ
      *ENDIF
      R0=NX(ND)
      Z0=NY(ND)
      R1=R0+UX(ND)
      Z1=Z0+UY(ND)
      *VWRITE,II,IR,IE,SS,ND,R0,Z0,R1,Z1,PC,NODP,NODS,SC,NODG,NODF
      (5(F6.0,','),6(F13.8,','),2(F3.0,','),F13.8,',',F12.7)
    *ENDDO
  *ENDDO
*ENDDO
*CFCLOS
ALLSEL,ALL
FINISH
/EXIT,NOSAVE
'''


def fluid_load(wet, seed):
    # REAL3 is the shaft-side path. REAL14 is a separate conditional inlet.
    if wet == 'dry':
        return ''
    parts = []
    pairs = {'inner': (3,), 'outer': (14,), 'both': (3, 14)}[wet]
    for pair in pairs:
        parts.append('''
ALLSEL,ALL
ESEL,S,TYPE,,3
ESEL,R,REAL,,{pair}
SFE,ALL,1,PRES,,%LSRP%
SFE,ALL,2,PRES,,-1,-1
*GET,EC,ELEM,0,COUNT
ELID=0
*DO,EE,1,EC
  ELID=ELNEXT(ELID)
  *GET,NI,ELEM,ELID,NODE,1
  *GET,NJ,ELEM,ELID,NODE,2
  SI=-1
  SJ=-1
  *IF,ABS(NY(NI)),LT,0.000001,THEN
    SI={seed}
  *ENDIF
  *IF,ABS(NY(NJ)),LT,0.000001,THEN
    SJ={seed}
  *ENDIF
  SFE,ELID,2,PRES,,SI,SJ
*ENDDO
'''.format(pair=pair, seed=seed))
    return ''.join(parts) + 'ALLSEL,ALL\n'


def build(args):
    original = make_deck(args.mesh, 0.24, args.yield_stress, args.fkn, args.interference, None, args.preload)
    cut = original.index('OUTRES,ALL,ALL')
    model = original[:cut]
    model = model.replace('/TITLE,Single R3 packing axial compression - no process pressure',
                          '/TITLE,R3 - axial overload, unload and pressure test')
    model = model.replace('KEYOPT,3,4,0\n', 'KEYOPT,3,4,0\nKEYOPT,3,14,3\n')
    for pair in (3, 14):
        criterion = '%LSRP%' if args.pcrit == 'track' else '0'
        model = model.replace('RMODIF,{},6,-0.50\n'.format(pair),
                              'RMODIF,{0},6,-0.50\nRMODIF,{0},27,{1}\nRMODIF,{0},28,0.06\n'.format(pair, criterion))
    if args.relief_support:
        model = model.replace('K,33,16.00000000,0.00000000', 'K,33,15.85000000,0.12000000')
        model = model.replace('K,35,11.00000000,0.00000000', 'K,35,11.15000000,0.12000000')
    if args.elastic:
        model = '\n'.join(line for line in model.split('\n') if not line.startswith(('TB,PLAS', 'TBDATA'))) 
    # Define the time table before the model refers to it in the real constants.
    model = model.replace('/UNITS,MPA\n', '''/UNITS,MPA
*DIM,LSRP,TABLE,3,1,1,TIME
LSRP(1,0)=8,9,10
LSRP(1,1)=0,20,20
''')
    model += '''OUTRES,ALL,LAST
RESCONTROL,DEFINE,NONE
D,UPPER,UY,-0.001
TIME,1
NSUBST,16,400,15
SOLVE
D,UPPER,UY,-0.040
TIME,2
NSUBST,20,350,12
SOLVE
'''
    if args.travel:
        target_travels = [item for item in (0.10, 0.20, 0.24, 0.28, 0.32, 0.35) if item < args.travel - 1.e-9]
        for index, travel in enumerate(target_travels + [args.travel], 1):
            model += 'D,UPPER,UY,-{:.7f}\nTIME,{:.7f}\nNSUBST,28,700,18\nSOLVE\n'.format(travel, 2 + index / 8)
    if args.load_path == 'force':
        model += '''KBC,0
DDELE,UPPER,UY,,,ON
F,UPPER,FY,-{:.8f}
TIME,8
NSUBST,60,1100,30
SOLVE
'''.format(args.preload)
    else:
        model += '''KBC,0
D,UPPER,UY,-0.0462
TIME,8
NSUBST,60,1100,30
SOLVE
'''
    if args.wet != 'dry':
        model += fluid_load(args.wet, args.seed)
        if args.relief_support:
            model += '''ALLSEL,ALL
LSEL,S,LINE,,1
NSLL,S,1
NSEL,R,LOC,X,,11.150
ESEL,S,TYPE,,1
ESEL,R,MAT,,1
SF,ALL,PRES,%LSRP%
ALLSEL,ALL
'''
        model += '''KBC,0
OUTRES,ALL,5
TIME,9
NSUBST,42,1600,32
SOLVE
TIME,10
NSUBST,18,600,12
SOLVE
'''
    model += 'FINISH\nSAVE\n' + state_output()
    args.case.mkdir(parents=True, exist_ok=True)
    (args.case / 'ring.inp').write_text(model, encoding='ascii')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('case', type=Path)
    cli.add_argument('--mesh', type=float, default=.08)
    cli.add_argument('--travel', type=float, default=0.)
    cli.add_argument('--preload', type=float, default=176.036)
    cli.add_argument('--yield-stress', type=float, default=10.683)
    cli.add_argument('--fkn', type=float, default=.5)
    cli.add_argument('--interference', type=float, default=.020)
    cli.add_argument('--wet', choices=('dry', 'inner', 'outer', 'both'), default='inner')
    cli.add_argument('--pcrit', choices=('track', 'zero'), default='track')
    cli.add_argument('--seed', choices=(1, 2), default=1, type=int)
    cli.add_argument('--elastic', action='store_true')
    cli.add_argument('--load-path', choices=('force', 'fixed'), default='force')
    cli.add_argument('--fluid-face', action='store_true', dest='fluid_face')
    cli.add_argument('--relief-support', '--exposed-inlet', action='store_true')
    cli.add_argument('--no-fluid-face', action='store_false', dest='fluid_face')
    cli.set_defaults(fluid_face=True)
    build(cli.parse_args())






