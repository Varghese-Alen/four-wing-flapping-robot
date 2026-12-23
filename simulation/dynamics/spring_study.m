function spring_study(aeroCsv, outDir)
% Independent MATLAB re-implementation of the drive inverse dynamics.
% 1) reproduces the published quasi-steady result (check against paper/model/results)
% 2) repeats the spring comparison with the hinge torque taken directly from the CFD
% aeroCsv: columns cycle,angle_deg,rate,accel,air_torque_mNm,... at 20 Hz (from fit_torque.py)
here = fileparts(mfilename('fullpath')); root = fullfile(here,'..','..');
c = jsondecode(fileread(fullfile(root,'paper','model','inputs','model-constants.json')));
mp = jsondecode(fileread(fullfile(root,'paper','model','inputs','mass-properties.json')));
if ~isfolder(outDir), mkdir(outDir); end
n = 8192; u = (0:n)'/n; th = c.phase_rad + 2*pi*u;
k = kin(th,c); k0 = kin(c.phase_rad,c); delta = k.beta - c.mean_beta_rad;
% coupler bodies (right hand; the left side is its mirror image)
dMc = zeros(n+1,1);
for i = 1:numel(mp)
    if iscell(mp), b = mp{i}; else, b = mp(i); end
    if ~strcmp(b.framephase,'coupler_linkage_solved_pose_not_fixed') || ~startsWith(b.id,'R'), continue, end
    r0 = b.com_m(1:2)' - k0.c; I = b.inertia_com_kgm2; if iscell(I), I = cell2mat(I); end
    a = k.gam - k0.gam; rr = [cos(a)*r0(1)-sin(a)*r0(2), sin(a)*r0(1)+cos(a)*r0(2)];
    pr = [-rr(:,2) rr(:,1)]; v = k.cp + pr.*k.gp; ac = k.cpp + pr.*k.gpp - rr.*k.gp.^2;
    dMc = dMc + 2e-3*b.mass_g*sum(v.*ac,2) + 2*I(3,3)*k.gp.*k.gpp;
end
ts = sign(delta).*interp1(c.spring_angle_rad,c.spring_torque_Nm,abs(delta),'linear','extrap');
lam = 0:0.005:6; mission = [17 18.5 20];
% ---- quasi-steady model of the paper
qs = @(f) deal(2*c.added_air_pair_kgm2*k.J.*k.H, 2*c.drag_one_wing_Nm_s2*k.J.*abs(k.J).*k.J);
% ---- CFD torque, one wing, last computed cycle, as a function of crank phase
A = readmatrix(aeroCsv); last = floor(max(A(:,1))+1e-6); s = A(:,1) > last-1+1e-9 & A(:,1) <= last+1e-9;
[~,im] = max(delta(1:end-1)); uRev = u(im);
ph = mod(A(s,1)-(last-1),1); [ph,ix] = unique(ph); T = A(s,5)*1e-3; T = T(ix);
Tair = interp1([ph-1;ph;ph+1],[T;T;T],mod(u-uRev,1),'linear');   % N m at 20 Hz
res = struct;
for model = ["paper_quasi_steady","openfoam_cfd"]
    P = zeros(numel(lam),3); 
    for j = 1:3
        w = 2*pi*mission(j);
        qi = 0.5*(2*c.groups.R.root*k.J.*k.H + dMc)*w^2;      % rigid inertia, one drive
        if model == "paper_quasi_steady"
            [am,dg] = qs(1); qa = (0.5*am + dg)*w^2;
        else
            qa = -2*Tair.*k.J*(mission(j)/20)^2;               % two wings; f^2 scaling at equal stroke
        end
        for i = 1:numel(lam)
            q = qi + qa + 2*lam(i)*ts.*k.J; P(i,j) = 2*trapz(u,max(q*w,0));
        end
    end
    Pm = mean(P,2); [Pf,i0] = min(Pm); [Pb,ib] = min(P);
    r = struct('P_no_spring_W',Pm(1),'P_best_fixed_W',Pf,'fixed_multiplier',lam(i0),'P_three_settings_W',mean(Pb), ...
        'menu_multipliers',lam(ib),'fixed_saving_percent',100*(1-Pf/Pm(1)),'three_vs_fixed_percent',100*(1-mean(Pb)/Pf));
    res.(model) = r; writematrix([lam' P Pm],fullfile(outDir,"power_"+model+".csv")); disp(model); disp(r)
end
% ---- forced response of one wing root about its spring: which frequency does it want to run at?
IaCFD = NaN; X = [A(s,4) A(s,3).*abs(A(s,3))]; q = X\(-A(s,5)*1e-3); IaCFD = q(1); G = q(2);
I0 = c.groups.R.root/2; kb = c.spring_torque_Nm(end)/c.spring_angle_rad(end); f = 6:0.5:34; amp = zeros(numel(f),2);
par = [c.added_air_pair_kgm2/2 c.drag_one_wing_Nm_s2; IaCFD G]; M0 = 0.010;
for m = 1:2
    for j = 1:numel(f)
        w = 2*pi*f(j); I = I0+par(m,1); 
        [~,y] = ode45(@(t,y)[y(2);(M0*sin(w*t)-kb*y(1)-par(m,2)*y(2)*abs(y(2)))/I], linspace(0,30/f(j),6001),[0;0],odeset('RelTol',1e-6,'AbsTol',1e-8));
        z = y(end-1000:end,1); amp(j,m) = rad2deg(max(z)-min(z))/2;
    end
end
writematrix([f' amp],fullfile(outDir,'forced_response.csv'));
res.fit = struct('CFD_added_inertia_kgm2',IaCFD,'CFD_drag_Nm_s2',G,'drive_moment_Nm',M0);
fid = fopen(fullfile(outDir,'spring_study.json'),'w'); fwrite(fid,jsonencode(res,'PrettyPrint',true)); fclose(fid);
end
function k = kin(th,c)
R=c.crank_m; G=c.ground_m; L=c.coupler_m; A=c.rocker_m;
C=[-G+R*cos(th), R*sin(th)]; d=sqrt(sum(C.^2,2)); x=(A^2-L^2+d.^2)./(2*d); h=sqrt(A^2-x.^2); pp=@(a)[-a(:,2) a(:,1)];
r=(x.*C+h.*pp(C))./d; k.beta=atan2(r(:,2),r(:,1)); cp=pp(C+[G 0]); cpp=-(C+[G 0]); D=C-r; b=pp(r); den=sum(D.*b,2);
J=sum(D.*cp,2)./den; H=(sum(cp.*cp,2)-2*sum(cp.*b,2).*J+(A^2+sum(D.*r,2)).*J.^2+sum(D.*cpp,2))./den;
rp=b.*J; rpp=b.*H-r.*J.^2; l=r-C; lp=rp-cp; lpp=rpp-cpp; X=@(a,b)a(:,1).*b(:,2)-a(:,2).*b(:,1);
k.J=J; k.H=H; k.c=C+[.025 -.003]; k.cp=cp; k.cpp=cpp; k.gam=atan2(l(:,2),l(:,1)); k.gp=X(l,lp)/L^2; k.gpp=X(l,lpp)/L^2;
end
