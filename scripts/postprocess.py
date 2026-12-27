#!/usr/bin/env python3
"""Regenerate data/*.csv and figures/*.png from the mesh-study runs.

    sh scripts/run_mesh_study.sh        # OpenFOAM 12, creates runs/n8, n12, n18
    python3 scripts/postprocess.py      # needs numpy, scipy, matplotlib

The finest run is used for every profile, field plot and summary value.
"""
import csv
import math
import re
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CloughTocher2DInterpolator, RegularGridInterpolator

ROOT = Path(__file__).resolve().parent.parent
DATA, FIG = ROOT / 'data', ROOT / 'figures'
LEVELS = [8, 12, 18]
R, L, RHO, MU, UM = 0.05, 0.5, 900.0, 0.1, 0.01
D, NU, AREA = 2 * R, MU / RHO, math.pi * R**2
G_HP = 32 * MU * UM / D**2          # Hagen-Poiseuille gradient, Pa/m
WINDOW = (0.25, 0.45)               # developed region used for the linear fit, m
X_PROFILE = 0.45


# ---------------------------------------------------------------- readers
def body(path):
    s = Path(path).read_text()
    return s[s.index('}') + 1:]


def ints(path):
    m = re.search(r'\n\s*(\d+)\s*\n\(', s := body(path))
    return np.array(s[m.end():].split(')')[0].split(), int)


def vectors(text, n):
    return np.array([v.split() for v in re.findall(r'\(([^()]+)\)', text)[:n]], float)


def internal(path):
    s = Path(path).read_text()
    s = s[s.index('internalField'):]
    m = re.search(r'\n\s*(\d+)\s*\n\(', s)
    n, t = int(m[1]), s[m.end():]
    if 'vector' in s[:m.start()]:
        return vectors(t, n)
    return np.array(t.split(')')[0].split(), float)


def geometry(poly):
    s = body(poly / 'points')
    m = re.search(r'\n\s*(\d+)\s*\n\(', s)
    P = vectors(s[m.end():], int(m[1]))
    s = body(poly / 'faces')
    m = re.search(r'\n\s*(\d+)\s*\n\(', s)
    F = [list(map(int, f.split())) for f in re.findall(r'\d+\(([^()]+)\)', s[m.end():])[:int(m[1])]]
    own, nei = ints(poly / 'owner'), ints(poly / 'neighbour')
    fc, S = np.zeros((len(F), 3)), np.zeros((len(F), 3))
    for i, f in enumerate(F):
        p = P[f]
        c, q = p.mean(0), np.roll(p, -1, 0)
        a = np.cross(p - c, q - c) / 2
        w = np.linalg.norm(a, axis=1)
        S[i], fc[i] = a.sum(0), ((c + p + q) / 3 * w[:, None]).sum(0) / w.sum()
    nc, ni = max(own.max(), nei.max()) + 1, len(nei)
    est, k = np.zeros((nc, 3)), np.zeros(nc)
    for idx, r in ((own, slice(None)), (nei, slice(0, ni))):
        np.add.at(est, idx, fc[r])
        np.add.at(k, idx, 1)
    est /= k[:, None]
    V, C = np.zeros(nc), np.zeros((nc, 3))
    for idx, sg, r in ((own, 1, slice(None)), (nei, -1, slice(0, ni))):
        v = sg * np.einsum('ij,ij->i', S[r], fc[r] - est[idx]) / 3
        np.add.at(V, idx, v)
        np.add.at(C, idx, v[:, None] * (0.75 * fc[r] + 0.25 * est[idx]))
    bnd = {a: (int(b), int(c)) for a, b, c in re.findall(
        r'(\w+)\s*\{[^}]*nFaces\s+(\d+);\s*startFace\s+(\d+);', (poly / 'boundary').read_text())}
    return P, F, S, C / V[:, None], V, bnd


def load(run):
    t = max((p.name for p in run.iterdir() if p.name.isdigit() and p.name != '0'), key=int)
    P, F, S, C, V, bnd = geometry(run / 'constant/polyMesh')
    U, p = internal(run / t / 'U'), internal(run / t / 'p') * RHO
    phi = body(run / t / 'phi')
    flux = {}
    for name in ('inlet', 'outlet'):
        s = phi[phi.index('boundaryField'):]
        s = s[re.search(rf'\b{name}\b', s).end():]
        m = re.search(r'(\d+)\s*\(', s[s.index('value'):])
        s = s[s.index('value'):][m.end():]
        flux[name] = np.array(s.split(')')[0].split(), float).sum()
    return dict(iters=int(t), P=P, F=F, S=S, C=C, V=V, bnd=bnd, U=U, p=p, flux=flux,
                log=(run / 'log.foamRun').read_text(), check=(run / 'log.checkMesh').read_text())


# ---------------------------------------------------------------- analysis
def exact(r):
    return 2 * UM * (1 - (r / R)**2)


def measures(c):
    x, r = c['C'][:, 0], np.hypot(c['C'][:, 1], c['C'][:, 2])
    m = (x > WINDOW[0]) & (x < WINDOW[1])
    grad = -np.polyfit(x[m], c['p'][m], 1)[0]
    e, V, u = exact(r[m]), c['V'][m], c['U'][m, 0]
    return dict(gradient=grad, umax=u.max(),
                l2=100 * math.sqrt((V * (u - e)**2).sum() / (V * e**2).sum()))


def planes(c):
    """Cells sorted into axial planes (the mesh is an extrusion along x)."""
    x = c['C'][:, 0].round(9)
    xs = np.unique(x)
    order = np.lexsort((c['C'][:, 2].round(9), c['C'][:, 1].round(9), x)).reshape(len(xs), -1)
    return xs, order


def wall_points(m=360):
    a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    return np.column_stack([R * np.cos(a), R * np.sin(a)])


def at_points(c, xs, order, pts):
    """u (no-slip wall included) and p at the (y, z) points of every plane."""
    yz = c['C'][order[0], 1:]
    w = wall_points()
    all_ = np.vstack([yz, w])
    vals = np.zeros((len(all_), len(xs), 3))
    vals[:len(yz)] = c['U'][order].transpose(1, 0, 2)
    u = CloughTocher2DInterpolator(all_, vals.reshape(len(all_), -1))(pts).reshape(len(pts), len(xs), 3)
    p = CloughTocher2DInterpolator(yz, c['p'][order].T)(pts)
    return u, p


def write(name, header, rows):
    with open(DATA / name, 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def history(log):
    num = r'([-+0-9.eE]+)'
    rows = []
    for blk in re.split(r'\nTime = ', log)[1:]:
        it = int(re.match(r'(\d+)', blk)[1])
        sol = {v: re.findall(rf'Solving for {v}, Initial residual = {num}, Final residual = {num}, No Iterations (\d+)', blk)
               for v in ('Ux', 'Uy', 'Uz', 'p')}
        ce = re.search(rf'sum local = {num}, global = {num}, cumulative = {num}', blk)
        t = re.search(rf'ExecutionTime = {num} s', blk)
        if not (sol['p'] and ce):
            continue
        U = [sol[v][0] for v in ('Ux', 'Uy', 'Uz')]
        rows.append([it, *(u[0] for u in U), sol['p'][0][0], *(u[1] for u in U), sol['p'][-1][1],
                     *(u[2] for u in U), len(sol['p']), *ce.groups(), t[1] if t else ''])
    return rows


def check(text, pattern):
    return re.search(pattern, text)[1]


def style(ax, xl, yl, title, legend=True):
    ax.set_xlabel(xl)
    ax.set_ylabel(yl)
    ax.set_title(title)
    ax.grid(alpha=0.25)
    if legend:
        ax.legend()


def save(fig, name):
    fig.savefig(FIG / name, dpi=160)
    plt.close(fig)


def main():
    cases = {n: load(ROOT / f'runs/n{n}') for n in LEVELS}
    meas = {n: measures(c) for n, c in cases.items()}

    # ---- mesh independence: observed order, Richardson value and GCI
    g = [meas[n]['gradient'] for n in LEVELS]
    ratio = LEVELS[1] / LEVELS[0]
    order_p = math.log((g[0] - g[1]) / (g[1] - g[2])) / math.log(ratio)
    ext = g[2] + (g[2] - g[1]) / (ratio**order_p - 1)
    gci = 125 * abs((g[2] - g[1]) / g[2]) / (ratio**order_p - 1)
    write('mesh_independence.csv',
          ['mesh', 'n', 'cells', 'simple_iterations', 'developed_gradient_Pa_m', 'gradient_error_percent',
           'velocity_L2_error_percent', 'Umax_cell_m_s'],
          [[f'O-grid hexahedra n={n}', n, len(cases[n]['V']), cases[n]['iters'], f"{meas[n]['gradient']:.6f}",
            f"{100 * (meas[n]['gradient'] / G_HP - 1):.4f}", f"{meas[n]['l2']:.4f}", f"{meas[n]['umax']:.8f}"]
           for n in LEVELS])
    write('grid_convergence.csv', ['metric', 'value', 'units'],
          [['refinement_ratio', ratio, '-'], ['observed_order', f'{order_p:.4f}', '-'],
           ['richardson_gradient', f'{ext:.6f}', 'Pa/m'], ['gci_fine', f'{gci:.4f}', '%'],
           ['hagen_poiseuille_gradient', f'{G_HP:.6f}', 'Pa/m']])

    # ---- finest mesh
    c, q = cases[LEVELS[-1]], meas[LEVELS[-1]]
    xs, order = planes(c)
    rr = np.linspace(0, R, 301)
    u, p = at_points(c, xs, order, np.column_stack([rr[:-1], np.zeros(300)]))
    prof = np.array([[np.interp(X_PROFILE, xs, u[i, :, k]) for k in range(3)] for i in range(300)] + [[0, 0, 0]])
    axis_u, axis_p = u[0], p[0]
    write('radial_velocity_x045.csv', ['r_m', 'U_mag_m_s', 'Ux_m_s', 'Uy_m_s', 'Uz_m_s'],
          [[f'{a:.8f}', f'{np.linalg.norm(v):.10g}', *(f'{w:.10g}' for w in v)] for a, v in zip(rr, prof)])
    write('axial_velocity.csv', ['x_m', 'U_mag_m_s', 'Ux_m_s', 'Uy_m_s', 'Uz_m_s'],
          [[f'{a:.8f}', f'{np.linalg.norm(v):.10g}', *(f'{w:.10g}' for w in v)] for a, v in zip(xs, axis_u)])
    write('axial_pressure.csv', ['x_m', 'p_kinematic_m2_s2', 'p_physical_Pa'],
          [[f'{a:.8f}', f'{v / RHO:.10g}', f'{v:.10g}'] for a, v in zip(xs, axis_p)])

    qi, qo = c['flux']['inlet'], c['flux']['outlet']
    mass = 100 * abs(abs(qi) - abs(qo)) / abs(qi)
    write('flow_balance.csv', ['quantity', 'value', 'units'],
          [['inlet_flux_signed', f'{qi:.12e}', 'm3/s'], ['outlet_flux_signed', f'{qo:.12e}', 'm3/s'],
           ['inlet_flux_magnitude', f'{abs(qi):.12e}', 'm3/s'], ['outlet_flux_magnitude', f'{abs(qo):.12e}', 'm3/s'],
           ['mass_conservation_error_percent', f'{mass:.4e}', '%'], ['mass_flow_rate', f'{abs(qi) * RHO:.12g}', 'kg/s']])
    write('boundary_patches.csv', ['patch', 'n_faces', 'start_face'], [[k, *v] for k, v in c['bnd'].items()])
    hist = history(c['log'])
    write('convergence_history.csv',
          ['iteration', 'Ux_initial', 'Uy_initial', 'Uz_initial', 'p_initial', 'Ux_final', 'Uy_final', 'Uz_final',
           'p_final_last', 'Ux_linear_iterations', 'Uy_linear_iterations', 'Uz_linear_iterations', 'p_solve_count',
           'continuity_local', 'continuity_global', 'continuity_cumulative', 'execution_time_s'], hist)

    # total pressure drop: area-averaged inlet pressure (zeroGradient, so the first plane); outlet p = 0
    w = c['V'][order[0]] / c['V'][order[0]].sum()
    pm = (c['p'][order] * w).sum(1)
    dp = pm[0]
    nf, num = c['bnd'], r'([-+0-9.eE]+)'
    chk = c['check']
    last = hist[-1]
    vol = c['V'].sum()
    rows = [
        ['diameter_m', D, 'm'], ['radius_m', R, 'm'], ['length_m', L, 'm'], ['density', RHO, 'kg/m3'],
        ['dynamic_viscosity', MU, 'Pa s'], ['kinematic_viscosity', NU, 'm2/s'], ['mean_inlet_velocity', UM, 'm/s'],
        ['cross_section_area_exact', AREA, 'm2'], ['flow_rate_exact_area', AREA * UM, 'm3/s'],
        ['reynolds_number', RHO * UM * D / MU, '-'], ['cad_volume', f'{AREA * L:.12g}', 'm3'],
        ['mesh_volume', f'{vol:.12g}', 'm3'], ['mesh_volume_error', f'{100 * abs(vol / (AREA * L) - 1):.6f}', '%'],
        ['points', len(c['P']), '-'], ['cells', len(c['V']), '-'], ['hexahedra', check(chk, r'hexahedra:\s+(\d+)'), '-'],
        ['max_non_orthogonality', check(chk, rf'non-orthogonality Max: {num}'), 'deg'],
        ['mean_non_orthogonality', check(chk, rf'average: {num}'), 'deg'],
        ['max_skewness', check(chk, rf'Max skewness = {num}'), '-'],
        ['max_aspect_ratio', check(chk, rf'Max aspect ratio = {num}'), '-'],
        ['min_determinant', check(chk, rf'determinant[^\n]*minimum: {num}'), '-'],
        ['simple_iterations', c['iters'], '-'], ['Q_in_abs', f'{abs(qi):.12e}', 'm3/s'],
        ['Q_out_abs', f'{abs(qo):.12e}', 'm3/s'],
        ['flow_rate_difference_from_exact_area', f'{100 * (abs(qi) / (AREA * UM) - 1):.6f}', '%'],
        ['mass_conservation_error', f'{mass:.4e}', '%'], ['mass_flow_rate', f'{abs(qi) * RHO:.12g}', 'kg/s'],
        ['delta_p_total_cfd', f'{dp:.6f}', 'Pa'], ['delta_p_hagen_poiseuille', G_HP * L, 'Pa'],
        ['delta_p_total_difference', f'{100 * (dp / (G_HP * L) - 1):.4f}', '%'],
        ['gradient_fit_window', f'{WINDOW[0]}-{WINDOW[1]}', 'm'],
        ['developed_pressure_gradient_cfd', f"{q['gradient']:.6f}", 'Pa/m'],
        ['hagen_poiseuille_gradient', G_HP, 'Pa/m'],
        ['developed_gradient_difference', f"{100 * (q['gradient'] / G_HP - 1):.4f}", '%'],
        ['U_centerline_x045', f'{prof[0, 0]:.8f}', 'm/s'], ['U_max_cell_developed', f"{q['umax']:.8f}", 'm/s'],
        ['U_max_hagen_poiseuille', 2 * UM, 'm/s'],
        ['U_centerline_difference', f'{100 * (prof[0, 0] / (2 * UM) - 1):.4f}', '%'],
        ['velocity_L2_error', f"{q['l2']:.4f}", '%'],
        ['final_continuity_local', last[13], '-'], ['final_continuity_global', last[14], '-'],
        ['final_continuity_cumulative', last[15], '-']]
    write('benchmark_summary.csv', ['metric', 'value', 'units'], rows)
    for r in rows:
        print(*r)
    print('gradients', g, 'order', order_p, 'extrapolated', ext, 'GCI %', gci)

    # ---------------------------------------------------------------- figures
    plt.rcParams.update({'font.size': 11, 'figure.constrained_layout.use': True})
    size = (9, 5.6)

    fig, ax = plt.subplots(figsize=size)
    cells = [len(cases[n]['V']) for n in LEVELS]
    ax.plot(cells, g, 'o-', label='OpenFOAM 12, structured O-grid')
    ax.axhline(G_HP, ls='--', color='C1', label='Hagen–Poiseuille, 3.2 Pa/m')
    for a, b in zip(cells, g):
        ax.annotate(f'{100 * (b / G_HP - 1):+.2f} %', (a, b), xytext=(6, 8), textcoords='offset points')
    ax.set_xscale('log')
    ax.set_xticks(cells, [f'{v:,}' for v in cells])
    ax.minorticks_off()
    ax.margins(x=0.12, y=0.15)
    style(ax, 'Cells', 'Developed pressure gradient [Pa/m]', 'Mesh independence')
    save(fig, 'mesh_independence.png')

    fig, axs = plt.subplots(1, 3, figsize=(13, 4.8))
    for ax, n in zip(axs, LEVELS):
        k = cases[n]
        a, b = k['bnd']['inlet']
        for f in k['F'][b:b + a]:
            y = k['P'][f + f[:1]]
            ax.plot(1e3 * y[:, 1], 1e3 * y[:, 2], color='C0', lw=0.6)
        ax.set_aspect('equal')
        style(ax, 'y [mm]', 'z [mm]', f"n = {n}: {len(k['V']):,} cells", legend=False)
        ax.grid(False)
    save(fig, 'mesh_sections.png')

    fig, ax = plt.subplots(figsize=size)
    ax.plot(xs, axis_p, label='CFD on axis')
    ax.plot([0, L], [G_HP * L, 0], '--', label='3.2 Pa/m fully developed reference')
    style(ax, 'x [m]', 'Pressure [Pa]', 'Axial pressure distribution')
    save(fig, 'axial_pressure_validation.png')

    fig, ax = plt.subplots(figsize=size)
    ax.plot(xs, axis_u[:, 0], label='CFD on axis')
    ax.axhline(2 * UM, ls='--', color='C1', label='Fully developed: 2 Um')
    style(ax, 'x [m]', 'Axial velocity [m/s]', 'Velocity development on the pipe axis')
    save(fig, 'axial_velocity.png')

    fig, ax = plt.subplots(figsize=size)
    ax.plot(rr, prof[:, 0], label='CFD at x = 0.45 m')
    ax.plot(rr, exact(rr), '--', label='Hagen–Poiseuille')
    style(ax, 'Radius r [m]', 'Axial velocity Ux [m/s]', 'Downstream radial velocity profile')
    save(fig, 'radial_velocity_validation.png')

    h = np.array([[float(v) for v in r[:5]] + [abs(float(r[13])), abs(float(r[14]))] for r in hist])
    fig, ax = plt.subplots(figsize=size)
    for i, v in enumerate(('Ux', 'Uy', 'Uz', 'p'), 1):
        ax.semilogy(h[:, 0], h[:, i], label=v)
    style(ax, 'SIMPLE iteration', 'Initial residual', 'OpenFOAM steady-solver convergence (n = 18)')
    save(fig, 'convergence_residuals.png')
    fig, ax = plt.subplots(figsize=size)
    ax.semilogy(h[:, 0], h[:, 5], label='local')
    ax.semilogy(h[:, 0], h[:, 6], label='global')
    style(ax, 'SIMPLE iteration', 'Absolute continuity error', 'Continuity-error history (n = 18)')
    save(fig, 'continuity_history.png')

    # field plots
    ys = np.linspace(-R, R, 161)
    uz, pz = at_points(c, xs, order, np.column_stack([ys[1:-1] * 0.99999, np.zeros(159)]))
    ux = np.vstack([np.zeros(len(xs)), uz[:, :, 0], np.zeros(len(xs))])
    uy = np.vstack([np.zeros(len(xs)), uz[:, :, 1], np.zeros(len(xs))])

    def section(values, label, title, name, cmap, y=ys, extra=None):
        fig, ax = plt.subplots(figsize=(12, 3.8))
        m = ax.pcolormesh(xs, y, values, cmap=cmap, shading='gouraud')
        fig.colorbar(m, ax=ax, label=label)
        if extra:
            extra(ax)
        ax.set_aspect('equal')
        ax.set_xlabel('x [m]')
        ax.set_ylabel('y [m]')
        ax.set_title(title)
        save(fig, name)

    section(ux, 'Ux [m/s]', 'Axial velocity, section z = 0', 'longitudinal_velocity.png', 'viridis')
    good = np.isfinite(pz).all(1)
    section(pz[good], 'p [Pa]', 'Pressure, section z = 0', 'longitudinal_pressure.png', 'coolwarm', y=ys[1:-1][good])

    xg = np.linspace(xs[0], xs[-1], 300)
    X, Y = np.meshgrid(xg, ys)
    fu, fv = (RegularGridInterpolator((ys, xs), a)(np.stack([Y, X], -1)) for a in (ux, uy))
    start = np.column_stack([np.full(17, xg[1]), np.linspace(-0.046, 0.046, 17)])
    section(ux, 'Ux [m/s]', 'Streamlines, section z = 0', 'streamlines.png', 'viridis',
            extra=lambda ax: ax.streamplot(xg, ys, fu, fv, start_points=start, color='white', linewidth=0.8,
                                           arrowsize=0.7, density=8, integration_direction='forward',
                                           broken_streamlines=False))
    sx, sy = np.meshgrid(np.linspace(0.01, 0.46, 13), np.linspace(-0.045, 0.045, 13))
    qv = [RegularGridInterpolator((ys, xs), a)(np.stack([sy, sx], -1)) for a in (ux, uy)]
    section(ux, 'Ux [m/s]', 'Velocity vectors, section z = 0', 'velocity_vectors.png', 'viridis',
            extra=lambda ax: ax.quiver(sx, sy, *qv, color='white', angles='xy', scale_units='xy', scale=0.6, width=0.0018))

    i = np.abs(xs - X_PROFILE).argmin()
    yz = np.vstack([c['C'][order[i], 1:], wall_points()])
    val = np.concatenate([c['U'][order[i], 0], np.zeros(360)])
    fig, ax = plt.subplots(figsize=(7.2, 6))
    m = ax.tripcolor(yz[:, 0], yz[:, 1], val, shading='gouraud', cmap='viridis')
    fig.colorbar(m, ax=ax, label='Ux [m/s]')
    ax.set_aspect('equal')
    ax.set_xlabel('y [m]')
    ax.set_ylabel('z [m]')
    ax.set_title(f'Axial velocity, cross-section x = {xs[i]:.3f} m')
    save(fig, 'cross_section_velocity_x045.png')


if __name__ == '__main__':
    main()
