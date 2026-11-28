import math
import matplotlib.pyplot as plt
import numpy as np

# ==========================================
# BASE DE DATOS (Basada en Perry y Doran)
# ==========================================
ENTALPIAS = {
    "Glucosa": -2805.0, "Sacarosa": -2226.0, "Almidón": -2500.0,
    "Biomasa": -550.0, "O2": 0.0, "CO2": -393.5, "H2O": -285.8, "NH3": -80.3
}

# Propiedades del Agua (Refrigerante a 20°C - Perry)
RHO_AGUA = 998.2 # kg/m3
MU_AGUA = 0.001002 # Pa.s
CP_AGUA = 4182.0 # J/kg.K
K_AGUA = 0.598 # W/m.K (Conductividad térmica)

# Propiedades Caldo de Cultivo (Aprox. Agua con biomasa - Doran)
RHO_CALDO = 1050.0 # kg/m3
MU_CALDO = 0.002 # Pa.s (Suele ser más viscoso)
CP_CALDO = 4000.0 # J/kg.K
K_CALDO = 0.550 # W/m.K

# ==========================================
# CÁLCULO DE COEFICIENTES DE CONVECCIÓN (h)
# ==========================================
def calcular_h_interno(diam_tubo_m, flujo_L_min):
    """Calcula h_i usando la correlación de Dittus-Boelter para agua."""
    flujo_m3_s = flujo_L_min / 60000.0
    area_tubo = math.pi * (diam_tubo_m**2) / 4.0
    velocidad = flujo_m3_s / area_tubo
    
    Re = (RHO_AGUA * velocidad * diam_tubo_m) / MU_AGUA
    Pr = (CP_AGUA * MU_AGUA) / K_AGUA
    
    # Dittus-Boelter para enfriamiento: Nu = 0.023 * Re^0.8 * Pr^0.3
    if Re > 2100:
        Nu = 0.023 * (Re**0.8) * (Pr**0.3)
        h = (Nu * K_AGUA) / diam_tubo_m
    else:
        # Si es laminar, usamos una aproximación conservadora
        h = 100.0 
    return h, velocidad, Re

def calcular_h_externo(vel_agita_rpm, diam_impulsor_m, diam_tanque_m):
    """Calcula h_o usando correlaciones de serpentín sumergido en tanque agitado."""
    # Velocidad del impulsor (m/s)
    v_tip = math.pi * diam_impulsor_m * (vel_agita_rpm / 60.0)
    
    # Re del tanque agitado
    Re_agita = (RHO_CALDO * v_tip * (diam_impulsor_m**2)) / MU_CALDO
    
    # Prandtl del caldo
    Pr_caldo = (CP_CALDO * MU_CALDO) / K_CALDO
    
    # Correlación simplificada para serpentín helicoidal (tipo Doran)
    # Nu = 0.76 * Re^0.67 * Pr^0.33
    Nu = 0.76 * (Re_agita**0.67) * (Pr_caldo**0.33)
    h = (Nu * K_CALDO) / diam_impulsor_m
    return h

# ==========================================
# BALANCE DE MATERIA Y CALOR
# ==========================================
def calcular_balance_materia(volumen_L, concentracion_max, Yxs, tiempo_fermentacion_h, tipo_sustrato):
    masa_biomasa = concentracion_max * volumen_L
    masa_sustrato_consumida = masa_biomasa / Yxs
    PM_sustrato = {"Glucosa": 180.0, "Sacarosa": 342.0, "Almidón": 162.0}
    pm = PM_sustrato.get(tipo_sustrato, 180.0)
    moles_sustrato = masa_sustrato_consumida / pm
    moles_O2 = moles_sustrato * 1.5 
    OUR = moles_O2 / (volumen_L * tiempo_fermentacion_h)
    return masa_sustrato_consumida, moles_O2, OUR, moles_sustrato

def calcular_entalpia_reaccion(moles_sustrato, tipo_sustrato):
    delta_H = (2 * ENTALPIAS["Biomasa"] + 2 * ENTALPIAS["CO2"] + 3 * ENTALPIAS["H2O"]) - \
              (1 * ENTALPIAS[tipo_sustrato] + 1.5 * ENTALPIAS["O2"] + 0.2 * ENTALPIAS["NH3"])
    return moles_sustrato * abs(delta_H)

def calcular_calor_generado(Q_reaccion_kJ, tiempo_h, potencia_agitacion_W):
    Q_bio_W = (Q_reaccion_kJ / tiempo_h) * 0.27778
    return Q_bio_W + potencia_agitacion_W

# ==========================================
# TRANSFERENCIA DE CALOR Y DISEÑO
# ==========================================
def calcular_delta_T_lm(T_ferm, T_in, T_out):
    dT1 = T_ferm - T_in
    dT2 = T_ferm - T_out
    if dT1 == dT2: return dT1
    if dT1 <= 0 or dT2 <= 0: return 0.1
    return (dT1 - dT2) / math.log(dT1 / dT2)

def calcular_U_global(h_interno, h_externo, espesor_pared, k_material, diam_tubo_m):
    r_interna = 1.0 / (h_interno * math.pi * diam_tubo_m)
    r_pared = math.log(1 + (2*espesor_pared/diam_tubo_m)) / (2 * math.pi * k_material)
    r_externa = 1.0 / (h_externo * math.pi * (diam_tubo_m + 2*espesor_pared))
    r_total = r_interna + r_pared + r_externa
    return 1.0 / (r_total * math.pi * diam_tubo_m)

def calcular_area_serpentin(Q, U, delta_T_lm):
    return Q / (U * delta_T_lm)

def calcular_geometria_espiral(area_req_m2, diam_tubo_m, diam_espiral_m):
    longitud_tubo = area_req_m2 / (math.pi * diam_tubo_m)
    num_vueltas = longitud_tubo / (math.pi * diam_espiral_m)
    return longitud_tubo, num_vueltas

def calcular_caida_presion(longitud_tubo_m, diam_tubo_m, velocidad, rugosidad=0.000045):
    Re = (RHO_AGUA * velocidad * diam_tubo_m) / MU_AGUA
    if Re < 2100:
        f = 16.0 / Re
    else:
        f = 0.25 / (math.log10((rugosidad / (3.7 * diam_tubo_m)) + (5.74 / (Re**0.9))))**2
    return f * (longitud_tubo_m / diam_tubo_m) * (RHO_AGUA * (velocidad**2) / 2)

# ==========================================
# GRÁFICO (SIN EL TEXTO DE LAS VUELTAS)
# ==========================================
def dibujar_espiral_3d(num_vueltas, diam_espiral_m, diam_tubo_m, longitud_tubo_m):
    fig = plt.figure(figsize=(8, 6))
    ax = fig.add_subplot(111, projection='3d')
    fig.patch.set_facecolor('#0E1117')
    ax.set_facecolor('#0E1117')
    
    radio = diam_espiral_m / 2
    vueltas_grafico = max(num_vueltas, 1.0) 
    t = np.linspace(0, vueltas_grafico * 2 * np.pi, 1000)
    paso_vertical = 0.1 
    x = radio * np.cos(t)
    y = radio * np.sin(t)
    z = t * (paso_vertical / (2 * np.pi))
    
    ax.plot(x, y, z, color='#00D4FF', linewidth=4)
    limite = radio * 1.5
    ax.set_xlim([-limite, limite])
    ax.set_ylim([-limite, limite])
    ax.set_zlim([0, z.max() * 1.2])
    
    ax.set_title('Vista 3D del Serpentín', color='white', pad=20, fontsize=14)
    ax.tick_params(colors='white')
    ax.grid(False) 
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.set_zticklabels([])
    
    ax.xaxis.pane.fill = False
    ax.yaxis.pane.fill = False
    ax.zaxis.pane.fill = False
    ax.xaxis.pane.set_edgecolor('#0E1117')
    ax.yaxis.pane.set_edgecolor('#0E1117')
    ax.zaxis.pane.set_edgecolor('#0E1117')
    
    return fig