"""Write an OpenFOAM 12 case: one rigid 140 mm wing, prescribed four-bar flapping, quiescent air.
usage: make_case.py CASE_DIR --base 0.025 --freq 20 --dt 5e-5 --cycles 3 --np 6
The whole mesh rotates rigidly with the wing (ALE), so mesh quality never changes."""
import argparse, os, math
from pathlib import Path
a=argparse.ArgumentParser(); a.add_argument('case'); a.add_argument('--base',type=float,default=.025)
a.add_argument('--freq',type=float,default=20); a.add_argument('--dt',type=float,default=5e-5)
a.add_argument('--cycles',type=float,default=3); a.add_argument('--np',type=int,default=6)
a.add_argument('--frames',type=int,default=40); a.add_argument('--level',type=int,default=4)
a.add_argument('--box',type=float,default=1.0); a.add_argument('--turb',default='laminar'); a=a.parse_args()
C=Path(a.case); [ (C/d).mkdir(parents=True,exist_ok=True) for d in ('0','constant/geometry','system')]
def w(name,cls,body):
    (C/name).write_text('FoamFile{format ascii; class %s; object %s;}\n%s\n'%(cls,Path(name).name,body),newline='\n')
# ---- wing planform (x span, z chord, y=0), metres, from the DC1/WM1 reference
P=[(0,0),(.14,0),(.14,-.058),(.065,-.088),(0,-.088)]
tri=[(0,1,2),(0,2,3),(0,3,4)]
(C/'constant/geometry/wing.stl').write_text('solid wing\n'+''.join('facet normal 0 1 0\nouter loop\n'+''.join(f'vertex {P[i][0]} 0 {P[i][1]}\n' for i in t)+'endloop\nendfacet\n' for t in tri)+'endsolid wing\n',newline='\n')
# ---- four-bar kinematics (same closure and constants as paper/model/scripts/engine.py)
R,G,L,A=.001626373275885983,.005,.0035,.004
MEAN=-2.366540495797631
def delta(th):
    x,y=-G+R*math.cos(th),R*math.sin(th); d=math.hypot(x,y); q=(A*A-L*L+d*d)/(2*d); h=math.sqrt(A*A-q*q)
    return math.atan2((q*y+h*x)/d,(q*x-h*y)/d)-MEAN
# angles are relative to the start pose (+24 deg): the mesh is built in that pose, so nothing jumps in step 1
N=200000; k=max(range(N),key=lambda i:delta(2*math.pi*i/N)); th0=2*math.pi*k/N   # start at a stroke reversal: wing at rest
T=1/a.freq; n=round(a.cycles*T/a.dt)+3
rows=[f'({i*a.dt:.10g} ((0 0 0) (0 0 {math.degrees(delta(th0+2*math.pi*a.freq*i*a.dt)-delta(th0)):.10f})))' for i in range(n)]
w('constant/motion','dictionary','')
(C/'constant/motion.table').write_text('(\n'+'\n'.join(rows)+'\n)\n',newline='\n'); (C/'constant/motion').unlink()
w('constant/dynamicMeshDict','dictionary','''mover{type motionSolver; libs ("libfvMotionSolvers.so"); motionSolver solidBody; select all;
solidBodyMotionFunction sixDoFMotion; CofG (0 0 0);
translationRotation {type table; format foam; file "$FOAM_CASE/constant/motion.table"; outOfBounds clamp;} }''')
w('constant/physicalProperties','dictionary','viscosityModel constant; nu 1.5e-05;')
w('constant/momentumTransport','dictionary','simulationType laminar;')
B=a.box; n_=round(B/a.base); x0,y0,z0=-.4*B-.0+0,-.5*B,-.55*B
n2=n_//2*2
w('system/blockMeshDict','dictionary',f'''vertices (({x0} {y0} {z0})({x0+B} {y0} {z0})({x0+B} {-y0} {z0})({x0} {-y0} {z0})
({x0} {y0} {z0+B})({x0+B} {y0} {z0+B})({x0+B} {-y0} {z0+B})({x0} {-y0} {z0+B}));
blocks (hex (0 1 2 3 4 5 6 7)({n2} {n2} {n2}) simpleGrading (1 1 1));
boundary (far{{type patch; faces ((0 3 2 1)(4 5 6 7)(0 1 5 4)(1 2 6 5)(2 3 7 6)(3 0 4 7));}});''')
w('system/surfaceFeaturesDict','dictionary','surfaces ("wing.stl"); includedAngle 150; subsetFeatures{nonManifoldEdges yes; openEdges yes;}')
l=a.level
w('system/snappyHexMeshDict','dictionary',f'''castellatedMesh true; snap true; addLayers false;
geometry{{ wing{{type triSurfaceMesh; file "wing.stl";}}
 wake{{type searchableBox; min (-0.03 -0.085 -0.145); max (0.185 0.085 0.04);}} outer{{type searchableBox; min (-0.1 -0.17 -0.25); max (0.26 0.17 0.12);}} }}
castellatedMeshControls{{ maxLocalCells 4000000; maxGlobalCells 6000000; minRefinementCells 0; maxLoadUnbalance 0.1; nCellsBetweenLevels 3;
 features ({{file "wing.eMesh"; level {l};}});
 refinementSurfaces{{wing{{level ({l} {l}); patchInfo{{type wall;}}}}}} resolveFeatureAngle 30;
 refinementRegions{{ wing{{mode distance; levels ((0.010 {l}));}} wake{{mode inside; level {l-1};}} outer{{mode inside; level {l-2};}} }}
 insidePoint (0.0713 0.0517 -0.0413); allowFreeStandingZoneFaces false; }}
snapControls{{nSmoothPatch 3; tolerance 2; nSolveIter 60; nRelaxIter 5; nFeatureSnapIter 15; implicitFeatureSnap false; explicitFeatureSnap true; multiRegionFeatureSnap false;}}
addLayersControls{{relativeSizes true; layers{{}} expansionRatio 1; finalLayerThickness 0.3; minThickness 0.1; nGrow 0; featureAngle 60; nRelaxIter 3; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10; maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedianAxisAngle 90; nBufferCellsNoExtrude 0; nLayerIter 50;}}
meshQualityControls{{maxNonOrtho 65; maxBoundarySkewness 20; maxInternalSkewness 4; maxConcave 80; minVol 1e-16; minTetQuality 1e-15; minArea -1; minTwist 0.02; minDeterminant 0.001; minFaceWeight 0.05; minVolRatio 0.01; minTriangleTwist -1; nSmoothScale 4; errorReduction 0.75;}}
mergeTolerance 1e-6;''')
w('system/decomposeParDict','dictionary',f'numberOfSubdomains {a.np}; method hierarchical; hierarchicalCoeffs{{n (3 {a.np//3} 1); order xyz;}}' if a.np%3==0 else f'numberOfSubdomains {a.np}; method scotch;')
w('system/controlDict','dictionary',f'''application foamRun; solver incompressibleFluid; startFrom latestTime; startTime 0; stopAt endTime; endTime {a.cycles*T:.8g};
deltaT {a.dt}; adjustTimeStep no; writeControl runTime; writeInterval {T/a.frames:.8g}; purgeWrite 0; writeFormat binary; writePrecision 8; timeFormat general; timePrecision 8; runTimeModifiable yes;
functions{{ forces{{type forces; libs ("libforces.so"); patches (wing); rho rhoInf; rhoInf 1.225; CofR (0 0 0); pitchAxis (0 0 1); writeControl timeStep; writeInterval 1; log no;}}
 cfl{{type CourantNo; libs ("libfieldFunctionObjects.so"); executeControl writeTime; writeControl none;}}
 Q{{type Q; libs ("libfieldFunctionObjects.so"); executeControl writeTime; writeControl writeTime;}}
 vort{{type vorticity; libs ("libfieldFunctionObjects.so"); executeControl writeTime; writeControl writeTime;}} }}''')
w('system/fvSchemes','dictionary','''ddtSchemes{default backward;} gradSchemes{default Gauss linear;} divSchemes{default none; div(phi,U) Gauss linearUpwind grad(U); div((nuEff*dev2(T(grad(U))))) Gauss linear;}
laplacianSchemes{default Gauss linear limited corrected 0.5;} interpolationSchemes{default linear;} snGradSchemes{default limited corrected 0.5;}''')
w('system/fvSolution','dictionary','''solvers{ "p.*|pcorr.*"{solver GAMG; smoother GaussSeidel; tolerance 1e-5; relTol 0.02;} pFinal{$p.*; solver GAMG; smoother GaussSeidel; tolerance 1e-5; relTol 0.005;}
 "pcorr.*"{solver GAMG; smoother GaussSeidel; tolerance 1e-3; relTol 0;} "U.*"{solver smoothSolver; smoother symGaussSeidel; tolerance 1e-7; relTol 0.01;} }
PIMPLE{correctPhi no; nOuterCorrectors 2; nCorrectors 2; nNonOrthogonalCorrectors 0; momentumPredictor yes;}'''.replace('$p.*; ',''))
w('0/U','volVectorField','dimensions [0 1 -1 0 0 0 0]; internalField uniform (0 0 0); boundaryField{ wing{type movingWallVelocity; value uniform (0 0 0);} far{type pressureInletOutletVelocity; value uniform (0 0 0);} }')
w('0/p','volScalarField','dimensions [0 2 -2 0 0 0 0]; internalField uniform 0; boundaryField{ wing{type zeroGradient;} far{type totalPressure; p0 uniform 0; value uniform 0;} }')
print('start crank angle',th0,'period',T,'rows',n)
