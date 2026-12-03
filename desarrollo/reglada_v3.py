import numpy as np
def tercer(a,b,da,db,lado):
    L=np.linalg.norm(b-a); x=(da**2-db**2+L**2)/(2*L); h=np.sqrt(max(da**2-x**2,0))
    u=(b-a)/L; n=np.array([-u[1],u[0]]); return a+u*x+lado*n*h
def desarrollar(A,B):
    n=len(A); FA=np.zeros((n,2)); FB=np.zeros((n,2)); FB[0]=[np.linalg.norm(B[0]-A[0]),0]; err=0
    for j in range(n-1):
        FA[j+1]=tercer(FA[j],FB[j],np.linalg.norm(A[j+1]-A[j]),np.linalg.norm(A[j+1]-B[j]),+1)
        FB[j+1]=tercer(FB[j],FA[j+1],np.linalg.norm(B[j+1]-B[j]),np.linalg.norm(B[j+1]-A[j+1]),-1)
        err=max(err,abs(np.linalg.norm(FB[j+1]-FA[j])-np.linalg.norm(B[j+1]-A[j])))
    return FA,FB,err
