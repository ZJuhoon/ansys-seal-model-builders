"""Build an axisymmetric MAPDL compression test of the CAD R3 packing ring."""

import argparse
import math
from pathlib import Path


def make_deck(mesh, travel, yield_stress, fkn, interference, peak_for_unload, preload):
    cmd = [
        '/FILNAME,ring', '/TITLE,Single R3 packing axial compression - no process pressure',
        '/PREP7', '/UNITS,MPA',
        'ET,1,PLANE183', 'KEYOPT,1,3,1',
        'ET,2,TARGE169', 'KEYOPT,2,10,1',
        'ET,3,CONTA172', 'KEYOPT,3,2,0', 'KEYOPT,3,4,0',
        'MP,EX,1,700', 'MP,PRXY,1,0.42', 'MP,DENS,1,2.10E-9',
        'TB,PLAS,1,1,,BISO', 'TBDATA,1,{:.8g},235.12'.format(yield_stress),
        'MP,EX,2,206000', 'MP,PRXY,2,0.30', 'MP,DENS,2,7.85E-9',
        'MP,MU,3,0.18',
        '! R3 from STEP, shifted +8.450 mm axially. Radius and thickness unchanged.',
        'K,1,{:.8f},0'.format(11.0-interference), 'K,2,13.5,2', 'K,3,16,0',
        'K,4,16,5', 'K,5,13.5,7', 'K,6,{:.8f},5'.format(11.0-interference),
        'L,1,2', 'L,2,3', 'L,3,4', 'L,4,5', 'L,5,6', 'L,6,1', 'L,2,5',
        'AL,1,7,5,6', 'AL,2,3,4,7',
        'ASEL,S,AREA,,1,2', 'AATT,1,,1', 'ALLSEL,ALL', 'MSHKEY,1',
    ]
    axial_div = int(math.ceil(5.0 / mesh))
    radial_div = int(math.ceil(math.hypot(2.5, 2.0) / mesh))
    for line in [1, 2, 4, 5]:
        cmd.append('LESIZE,{},,,{}'.format(line, radial_div))
    for line in [3, 6, 7]:
        cmd.append('LESIZE,{},,,{}'.format(line, axial_div))
    cmd.extend(['ASEL,S,AREA,,1,2', 'AMESH,ALL', 'ALLSEL,ALL', 'MSHKEY,0', 'ESIZE,0.25'])

    def tool(name, area, first_point, first_line, points, constrain_x=True, constrain_y=True):
        cmd.append('! ' + name)
        keys = list(range(first_point, first_point + len(points)))
        for key, point in zip(keys, points):
            cmd.append('K,{},{:.8f},{:.8f}'.format(key, *point))
        for key, following in zip(keys, keys[1:] + keys[:1]):
            cmd.append('L,{},{}'.format(key, following))
        cmd.extend([
            'AL,' + ','.join(str(line) for line in range(first_line, first_line + len(points))),
            'ASEL,S,AREA,,{}'.format(area), 'AATT,2,,1', 'AMESH,ALL',
            'NSLA,S,1', 'CM,{},NODE'.format(name),
        ])
        if constrain_x:
            cmd.append('D,ALL,UX,0')
        if constrain_y:
            cmd.append('D,ALL,UY,0')
        cmd.append('ALLSEL,ALL')


    tool('SHAFT_TOOL', 3, 11, 8, [(10, -3), (11.0, -3), (11.0, 10), (10, 10)])
    tool('BORE_TOOL', 4, 21, 12, [(16, -3), (17, -3), (17, 10), (16, 10)])
    tool('LOWER_TOOL', 5, 31, 16, [(11, -2), (16, -2), (16, 0), (13.5, 2), (11, 0)])
    # The actual follower profile is shifted down the initial 0.050 mm apex gap.
    # Reported press travel is measured from this first-touch datum.
    tool('UPPER_TOOL', 6, 41, 21,
         [(11.2, 5.316826), (13.5, 7.05), (15.8, 5.316826), (15.8, 8.95), (11.2, 8.95)],
         constrain_y=False)
    cmd.extend([
        'CMSEL,S,UPPER_TOOL', '*GET,UPPER,NODE,0,NUM,MIN', 'CP,1,UY,ALL',
        'D,UPPER,UY,0', 'ALLSEL,ALL',
    ])
    for pair, contact, target in [(3, 6, 9), (14, 3, 15), (12, 1, 19), (13, 2, 18),
                                  (10, 5, 21), (11, 4, 22)]:
        cmd.extend(['R,{},,,{:.8g},-0.001'.format(pair, fkn), 'RMODIF,{},6,-0.50'.format(pair)])
        for line, element_type, mat in [(target, 2, 2), (contact, 3, 3)]:
            cmd.extend([
                'ALLSEL,ALL', 'LSEL,S,LINE,,{}'.format(line), 'NSLL,S,1', 'ESEL,S,TYPE,,1',
                'TYPE,{}'.format(element_type), 'REAL,{}'.format(pair), 'MAT,{}'.format(mat),
                'ESURF', 'ALLSEL,ALL',
            ])
    cmd.extend([
        'ESEL,S,TYPE,,1', 'ESEL,R,MAT,,1', 'CM,PACKING,ELEM', 'ALLSEL,ALL', 'FINISH',
        '/SOLU', 'ANTYPE,STATIC', 'NLGEOM,ON', 'EQSLV,SPARSE', 'NROPT,UNSYM',
        'PRED,OFF', 'LNSRCH,ON', 'NEQIT,55', 'AUTOTS,ON', 'KBC,0',
        'CNVTOL,F,,0.003,0.5', 'OUTRES,ALL,ALL',
        'CMSEL,S,SHAFT_TOOL', 'ALLSEL,ALL',
        'D,UPPER,UY,-0.001', 'TIME,1', 'NSUBST,25,400,15', 'SOLVE',
    ])
    if peak_for_unload is None:
        cmd.extend([
            'D,UPPER,UY,{:.8g}'.format(-travel), 'TIME,2', 'NSUBST,80,1500,60', 'SOLVE', 'FINISH',
        ])
    else:
        # Establish a small preload reference before maximum compression.
        cmd.extend([
            '/POST1', 'SET,1,LAST', '*GET,SEATF,NODE,UPPER,RF,FY', 'FINISH', '/SOLU',
            'DDELE,UPPER,UY', 'F,UPPER,FY,SEATF', 'TIME,2', 'KBC,1', 'NSUBST,1,10,1', 'SOLVE',
            'F,UPPER,FY,{:.8g}'.format(-preload), 'TIME,3', 'KBC,0', 'NSUBST,10,250,10', 'SOLVE',
            '/POST1', 'SET,3,LAST', '*GET,SEATU,NODE,UPPER,U,Y', 'FINISH', '/SOLU',
            'KBC,1', 'FDELE,UPPER,FY', 'D,UPPER,UY,SEATU', 'TIME,4', 'NSUBST,1,10,1', 'SOLVE',
            'KBC,0', 'D,UPPER,UY,{:.8g}'.format(-peak_for_unload), 'TIME,5', 'NSUBST,65,1100,40', 'SOLVE',
            '/POST1', 'SET,5,LAST', '*GET,PEAKF,NODE,UPPER,RF,FY', 'FINISH', '/SOLU',
            'KBC,1', 'DDELE,UPPER,UY', 'F,UPPER,FY,PEAKF', 'TIME,6', 'NSUBST,1,10,1', 'SOLVE',
            'KBC,0', 'F,UPPER,FY,{:.8g}'.format(-preload), 'TIME,7', 'NSUBST,40,1000,30', 'SOLVE', 'FINISH',
        ])
    cmd.extend(['SAVE', 'FINISH'])
    return '\n'.join(cmd) + '\n'


POST = r'''
RESUME,ring,db
/POST1
FILE,ring,rst
ALLSEL,ALL
SET,LAST
*GET,NSET,ACTIVE,0,SET,NSET
*GET,UPPER,NODE,0,NUM,MIN
CMSEL,S,UPPER_TOOL
*GET,UPPER,NODE,0,NUM,MIN
ALLSEL,ALL
*CFOPEN,state,csv
*VWRITE,'idx'
%C,ls,sub,time,upper_u_mm,upper_rf_N,shaft_rf_N,bore_rf_N,lower_rf_N,packing_vol_mm3,peq_mean,peq_peak,peq_ge002_frac,peq_ge02_frac
*CFCLOS
*CFOPEN,lip,csv
*VWRITE,'idx'
%C,elem,ni,nj,pres_avg,pres_i,pres_j,stat_i,stat_j,gap_avg,z_i,z_j,r_i,r_j
*CFCLOS
*DO,II,1,NSET
  ALLSEL,ALL
  SET,,,,,,,II
  *GET,LOSTEP,ACTIVE,0,SET,LSTP
  *GET,SUBSTEP,ACTIVE,0,SET,SBST
  *GET,TIMEVAL,ACTIVE,0,SET,TIME
  *IF,TIMEVAL,GT,10,THEN
    *EXIT
  *ENDIF
  UPF=0
  *GET,UPF,NODE,UPPER,RF,FY
  *GET,UPU,NODE,UPPER,U,Y
  *DIM,FORCES,ARRAY,3
  *DO,JJ,1,3
    *IF,JJ,EQ,1,THEN
      CMSEL,S,SHAFT_TOOL
    *ELSEIF,JJ,EQ,2,THEN
      CMSEL,S,BORE_TOOL
    *ELSE
      CMSEL,S,LOWER_TOOL
    *ENDIF
    *GET,NCOUNT,NODE,0,COUNT
    INODE=0
    OUTRF=0
    *DO,KK,1,NCOUNT
      INODE=NDNEXT(INODE)
      NRFY=0
      *GET,NRFY,NODE,INODE,RF,FY
      OUTRF=OUTRF+NRFY
    *ENDDO
    FORCES(JJ)=OUTRF
  *ENDDO
  ALLSEL,ALL
  CMSEL,S,PACKING
  ETABLE,ERAS
  ETABLE,PL,NL,EPEQ
  ETABLE,EV,VOLU
  *GET,NECOUNT,ELEM,0,COUNT
  IE=0
  VOLSUM=0
  WK=0
  MAXP=0
  ACT=0
  HI=0
  *DO,KK,1,NECOUNT
    IE=ELNEXT(IE)
    *GET,W,ELEM,IE,ETAB,EV
    *GET,EPQ,ELEM,IE,ETAB,PL
    VOLSUM=VOLSUM+W
    WK=WK+W*EPQ
    MAXP=MAX(MAXP,EPQ)
    *IF,EPQ,GE,0.002,THEN
      ACT=ACT+W
    *ENDIF
    *IF,EPQ,GE,0.02,THEN
      HI=HI+W
    *ENDIF
  *ENDDO
  PAVG=WK/VOLSUM
  VFRAC=ACT/VOLSUM
  HIFRAC=HI/VOLSUM
  *CFOPEN,state,csv,,APPEND
  *VWRITE,II,LOSTEP,SUBSTEP,TIMEVAL,UPU,UPF,FORCES(1),FORCES(2),FORCES(3),VOLSUM,PAVG,MAXP,VFRAC,HIFRAC
  (F6.0,2(',',F6.0),11(',',E15.7))
  *CFCLOS
  *DEL,FORCES
  ALLSEL,ALL
  ESEL,S,TYPE,,3
  ESEL,R,REAL,,3
  ETABLE,ERAS
  ETABLE,AP,SMISC,5
  ETABLE,PII,SMISC,1
  ETABLE,PJJ,SMISC,2
  ETABLE,SII,NMISC,1
  ETABLE,SJJ,NMISC,2
  ETABLE,CGAP,CONT,GAP
  *GET,NC,ELEM,0,COUNT
  IE=0
  *CFOPEN,lip,csv,,APPEND
  *DO,KK,1,NC
    IE=ELNEXT(IE)
    *GET,NI,ELEM,IE,NODE,1
    *GET,NJ,ELEM,IE,NODE,2
    *GET,PAVG,ELEM,IE,ETAB,AP
    *GET,PV1,ELEM,IE,ETAB,PII
    *GET,PV2,ELEM,IE,ETAB,PJJ
    *GET,STAT1,ELEM,IE,ETAB,SII
    *GET,STAT2,ELEM,IE,ETAB,SJJ
    *GET,GAPV,ELEM,IE,ETAB,CGAP
    ZI=NY(NI)+UY(NI)
    ZJ=NY(NJ)+UY(NJ)
    XI=NX(NI)+UX(NI)
    XJ=NX(NJ)+UX(NJ)
    *VWRITE,II,IE,NI,NJ,PAVG,PV1,PV2,STAT1,STAT2,GAPV,ZI,ZJ,XI,XJ
    (F6.0,3(',',F8.0),3(',',F10.4),2(',',F3.0),5(',',F11.6))
  *ENDDO
  *CFCLOS
*ENDDO
ALLSEL,ALL
FINISH
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', type=Path)
    parser.add_argument('--mesh', type=float, default=0.16)
    parser.add_argument('--travel', type=float, default=0.6)
    parser.add_argument('--yield-stress', type=float, default=10.683)
    parser.add_argument('--fkn', type=float, default=0.5)
    parser.add_argument('--interference', type=float, default=0.020)
    parser.add_argument('--peak-for-unload', type=float)
    parser.add_argument('--preload', type=float, default=20.0)
    args = parser.parse_args()
    args.case.mkdir(exist_ok=True, parents=True)
    (args.case / 'ring.inp').write_text(make_deck(args.mesh, args.travel, args.yield_stress,
        args.fkn, args.interference, args.peak_for_unload, args.preload), encoding='ascii')
    (args.case / 'read_ring.inp').write_text(POST, encoding='ascii')


if __name__ == '__main__':
    main()
