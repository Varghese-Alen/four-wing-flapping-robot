import os,sys,math
from paraview.simple import *
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from fit_torque import kinematics
from vtkmodules.util.numpy_support import vtk_to_numpy
THEME={'light':((0.949,0.918,0.863),(0.063,0.071,0.067)),'dark':((0.063,0.071,0.067),(0.949,0.918,0.863))}
def open_case(case,regions=('internalMesh','patch/wing')):
    f=case+'/case.foam'; open(f,'a').close()
    r=OpenFOAMReader(FileName=f); r.CaseType='Decomposed Case'; r.MeshRegions=list(regions); r.CellArrays=['p','U','Q','vorticity']; r.Createcelltopointfiltereddata=1
    r.UpdatePipelineInformation(); return r
def rel_angle(t,f=20.):       # rotation of the mesh from its starting pose (deg); true hinge angle = rel + 24
    d,_,_=kinematics(np.array([t]),f); d0,_,_=kinematics(np.array([0.]),f); return math.degrees(d[0]-d0[0])
