import streamlit as st
import calculos as calc

st.set_page_config(page_title="Diseño de Serpentín", page_icon="🧊", layout="wide")

st.title("🧊 Herramienta de Diseño: Serpentín de Enfriamiento")
st.subheader("Biorreactor Aeróbico - Balance de Materia y Energía")
st.markdown("---")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🧪 Balance de Materia", "🌡️ Transferencia de Calor", "🌀 Hidráulica y Geometría", "📊 Resultados", "📚 Base de Datos"
])

with tab1:
    st.header("1. Balance de Materia y Calor")
    tipo_sustrato = st.selectbox("Selecciona el tipo de sustrato:", ["Glucosa", "Sacarosa", "Almidón"])
    
    col1, col2 = st.columns(2)
    with col1:
        volumen = st.number_input("Volumen del biorreactor (L)", value=1000.0, step=100.0)
        tiempo_ferm = st.number_input("Tiempo de fermentación (h)", value=24.0)
    with col2:
        opcion_calculo = st.radio("Calcular biomasa en base a:", ["Concentración Máxima", "Rendimiento Yxs"])
        if opcion_calculo == "Concentración Máxima":
            conc_biomasa = st.number_input("Concentración máxima de biomasa (g/L)", value=20.0)
            Yxs = 0.5
        else:
            Yxs = st.number_input("Rendimiento Yx/s (g/g)", value=0.5, step=0.05)
            conc_biomasa = 20.0
    pot_agita = st.number_input("Potencia de agitación (W)", value=500.0, step=50.0)

with tab2:
    st.header("2. Transferencia de Calor")
    st.info("El software calculará automáticamente los coeficientes de convección (h) basándose en las condiciones de operación.")
    
    col3, col4 = st.columns(2)
    with col3:
        st.subheader("Condiciones del Tanque")
        rpm_agita = st.number_input("Velocidad de agitación (RPM)", value=200.0)
        diam_impulsor = st.number_input("Diámetro del impulsor (m)", value=0.3)
        diam_tanque = st.number_input("Diámetro del tanque (m)", value=1.0)
        
        espesor = st.number_input("Espesor de la pared (m)", value=0.003, format="%.4f")
        k_mat = st.number_input("Conductividad del acero (W/mK)", value=16.0)
    
    with col4:
        st.subheader("Temperaturas")
        T_ferm = st.number_input("Temperatura de fermentación (°C)", value=37.0)
        T_in = st.number_input("Temperatura de entrada del agua (°C)", value=20.0)
        T_out = st.number_input("Temperatura de salida del agua (°C)", value=25.0)

with tab3:
    st.header("3. Hidráulica y Geometría")
    col5, col6 = st.columns(2)
    with col5:
        diam_tubo = st.number_input("Diámetro del tubo (m)", value=0.0254, format="%.4f")
        diam_espiral = st.number_input("Diámetro de la espiral (m)", value=0.5, format="%.2f")
    with col6:
        st.subheader("Refrigerante (Agua)")
        flujo_L_min = st.number_input("Flujo volumétrico (L/min)", value=10.0, step=1.0)

with tab4:
    st.header("4. Resultados del Diseño")
    if st.button("Calcular Diseño Completo", type="primary", use_container_width=True):
        # 1. Balance
        masa_sustrato, moles_O2, OUR, moles_sustrato = calc.calcular_balance_materia(volumen, conc_biomasa, Yxs, tiempo_ferm, tipo_sustrato)
        Q_reaccion_kJ = calc.calcular_entalpia_reaccion(moles_sustrato, tipo_sustrato)
        Q = calc.calcular_calor_generado(Q_reaccion_kJ, tiempo_ferm, pot_agita)
        
        # 2. Coeficientes de convección
        h_i, velocidad, Re_agua = calc.calcular_h_interno(diam_tubo, flujo_L_min)
        h_o = calc.calcular_h_externo(rpm_agita, diam_impulsor, diam_tanque)
        
        # 3. Transferencia
        dT_lm = calc.calcular_delta_T_lm(T_ferm, T_in, T_out)
        U = calc.calcular_U_global(h_i, h_o, espesor, k_mat, diam_tubo)
        Area = calc.calcular_area_serpentin(Q, U, dT_lm)
        
        # 4. Geometría e Hidráulica
        longitud, vueltas = calc.calcular_geometria_espiral(Area, diam_tubo, diam_espiral)
        dP = calc.calcular_caida_presion(longitud, diam_tubo, velocidad)
        
        # MOSTRAR
        st.success("¡Cálculos realizados con éxito!")
        
        st.subheader("Coeficientes Calculados")
        c_h1, c_h2 = st.columns(2)
        c_h1.metric("h interno (calculado)", f"{h_i:.1f} W/m²K")
        c_h2.metric("h externo (calculado)", f"{h_o:.1f} W/m²K")
        
        st.divider()
        c1, c2, c3 = st.columns(3)
        c1.metric("Calor Total (Q)", f"{Q:.1f} W")
        c2.metric("Coef. Global (U)", f"{U:.1f} W/m²K")
        c3.metric("Área Requerida", f"{Area:.2f} m²")
        
        st.divider()
        st.subheader("Resultados de Hidráulica")
        st.write(f"**Velocidad calculada:** {velocidad:.3f} m/s")
        st.write(f"**Reynolds del agua:** {Re_agua:,.0f}")
        st.metric("Caída de Presión (ΔP)", f"{dP/1000:.2f} kPa")
        
        st.divider()
        st.subheader("Diseño del Serpentín")
        c4, c5 = st.columns(2)
        c4.metric("Longitud del Tubo", f"{longitud:.2f} m")
        c5.metric("Número de Vueltas", f"{vueltas:.1f} vueltas")
        
        fig = calc.dibujar_espiral_3d(vueltas, diam_espiral, diam_tubo, longitud)
        st.pyplot(fig)

with tab5:
    st.header("Base de Datos de Propiedades (Perry & Doran)")
    st.write("El software utiliza los siguientes valores constantes obtenidos de literatura para realizar los cálculos:")
    
    st.subheader("Propiedades del Agua (Refrigerante a 20°C)")
    datos_agua = {
        "Propiedad": ["Densidad (ρ)", "Viscosidad dinámica (μ)", "Calor específico (Cp)", "Conductividad (k)"],
        "Valor": ["998.2 kg/m³", "0.001002 Pa·s", "4182 J/kg·K", "0.598 W/m·K"],
        "Fuente": ["Perry's Handbook", "Perry's Handbook", "Perry's Handbook", "Perry's Handbook"]
    }
    st.table(datos_agua)
    
    st.subheader("Propiedades del Caldo de Cultivo")
    datos_caldo = {
        "Propiedad": ["Densidad (ρ)", "Viscosidad dinámica (μ)", "Calor específico (Cp)", "Conductividad (k)"],
        "Valor": ["1050.0 kg/m³", "0.002 Pa·s", "4000 J/kg·K", "0.550 W/m·K"],
        "Fuente": ["Doran (2013)", "Doran (2013)", "Doran (2013)", "Doran (2013)"]
    }
    st.table(datos_caldo)
    
    st.subheader("Entalpías de Formación Estándar (kJ/mol)")
    datos_entalpia = {
        "Sustancia": ["Glucosa", "Sacarosa", "Almidón", "Biomasa", "O₂", "CO₂", "H₂O", "NH₃"],
        "Entalpía (kJ/mol)": ["-2805.0", "-2226.0", "-2500.0", "-550.0", "0.0", "-393.5", "-285.8", "-80.3"]
    }
    st.table(datos_entalpia)