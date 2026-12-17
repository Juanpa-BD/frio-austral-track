import { useEffect, useState } from "react";
import apiClient from "./api/client";

function extraerMensajeError(err) {
  const data = err?.response?.data;
  if (!data) return "No fue posible conectar con el servidor API.";
  if (typeof data === "string") return data;
  if (data.detail) {
    return Array.isArray(data.detail) ? data.detail.join(" ") : data.detail;
  }
  const firstKey = Object.keys(data)[0];
  if (firstKey) {
    const val = data[firstKey];
    return Array.isArray(val) ? `${firstKey}: ${val.join(" ")}` : `${firstKey}: ${val}`;
  }
  return "Error de validación en la solicitud.";
}

export default function App() {
  const [usuario, setUsuario] = useState(() => {
    const saved = localStorage.getItem("usuario_logistica");
    return saved ? JSON.parse(saved) : null;
  });
  const [credentials, setCredentials] = useState({ username: "", password: "" });
  const [mensaje, setMensaje] = useState({ tipo: "", texto: "" });
  const [cargando, setCargando] = useState(false);

  const [dashboard, setDashboard] = useState(null);
  const [vehiculos, setVehiculos] = useState([]);
  const [rutas, setRutas] = useState([]);
  const [cargas, setCargas] = useState([]);
  const [viajes, setViajes] = useState([]);

  const [filtrosViaje, setFiltrosViaje] = useState({
    estado: "",
    sede: "",
    fecha_desde: "",
    fecha_hasta: "",
  });

  const [nuevoViaje, setNuevoViaje] = useState({
    codigo: "",
    vehiculo: "",
    conductor: "",
    ruta: "",
    cargas: [],
    fecha_salida_programada: "",
    fecha_llegada_estimada: "",
    observaciones: "",
  });

  const esCabina = usuario?.rol === "conductor";

  const cargarDatosOperacionales = async (customFiltros = filtrosViaje) => {
    setCargando(true);
    try {
      const params = Object.fromEntries(
        Object.entries(customFiltros).filter(([, v]) => v !== "")
      );
      const [dashRes, viajesRes] = await Promise.all([
        apiClient.get("/dashboard/"),
        apiClient.get("/viajes/", { params }),
      ]);
      setDashboard(dashRes.data);
      setViajes(viajesRes.data);

      if (usuario?.rol !== "conductor") {
        const [vehRes, rutRes, carRes] = await Promise.all([
          apiClient.get("/vehiculos/"),
          apiClient.get("/rutas/"),
          apiClient.get("/cargas/"),
        ]);
        setVehiculos(vehRes.data);
        setRutas(rutRes.data);
        setCargas(carRes.data);
      }
    } catch (err) {
      setMensaje({ tipo: "error", texto: extraerMensajeError(err) });
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    if (usuario) {
      cargarDatosOperacionales();
    }
  }, [usuario]);

  const handleLogin = async (e) => {
    e.preventDefault();
    setMensaje({ tipo: "", texto: "" });
    setCargando(true);
    try {
      const res = await apiClient.post("/auth/login/", credentials);
      localStorage.setItem("access_token", res.data.access);
      localStorage.setItem("refresh_token", res.data.refresh);
      localStorage.setItem("usuario_logistica", JSON.stringify(res.data.usuario));
      setUsuario(res.data.usuario);
      setMensaje({
        tipo: "ok",
        texto: `Sesión iniciada como ${res.data.usuario.nombre_completo} (${res.data.usuario.rol}).`,
      });
    } catch (err) {
      setMensaje({ tipo: "error", texto: extraerMensajeError(err) });
    } finally {
      setCargando(false);
    }
  };

  const handleLogout = async () => {
    const refresh = localStorage.getItem("refresh_token");
    try {
      if (refresh) {
        await apiClient.post("/auth/logout/", { refresh });
      }
    } catch {
      // Limpia sesión local aunque el token ya estuviera vencido
    } finally {
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");
      localStorage.removeItem("usuario_logistica");
      setUsuario(null);
      setDashboard(null);
      setViajes([]);
      setMensaje({ tipo: "ok", texto: "Sesión cerrada." });
    }
  };

  const handleCrearViaje = async (e) => {
    e.preventDefault();
    setMensaje({ tipo: "", texto: "" });
    try {
      await apiClient.post("/viajes/", {
        ...nuevoViaje,
        vehiculo: Number(nuevoViaje.vehiculo),
        conductor: Number(nuevoViaje.conductor),
        ruta: Number(nuevoViaje.ruta),
        cargas: nuevoViaje.cargas.map(Number),
      });
      setMensaje({ tipo: "ok", texto: "Viaje programado correctamente en MySQL." });
      setNuevoViaje({
        codigo: "",
        vehiculo: "",
        conductor: "",
        ruta: "",
        cargas: [],
        fecha_salida_programada: "",
        fecha_llegada_estimada: "",
        observaciones: "",
      });
      await cargarDatosOperacionales();
    } catch (err) {
      setMensaje({ tipo: "error", texto: extraerMensajeError(err) });
    }
  };

  const handleCambiarEstado = async (viajeId, nuevoEstado) => {
    setMensaje({ tipo: "", texto: "" });
    try {
      await apiClient.post(`/viajes/${viajeId}/cambiar-estado/`, {
        estado: nuevoEstado,
      });
      setMensaje({ tipo: "ok", texto: `Estado actualizado a '${nuevoEstado}'.` });
      await cargarDatosOperacionales();
    } catch (err) {
      setMensaje({ tipo: "error", texto: extraerMensajeError(err) });
    }
  };

  if (!usuario) {
    return (
      <main className="app-shell">
        <section className="bento-card login-box">
          <div className="card-label">Frío-Austral Track · Anexo A</div>
          <h1 className="brand-title">Acceso Operacional</h1>
          <p className="brand-subtitle">
            Gestión logística y operacional de carga refrigerada (JWT + DRF)
          </p>

          {mensaje.texto && (
            <div
              className={`alert-banner ${mensaje.tipo === "error" ? "alert-error" : "alert-ok"}`}
              style={{ marginTop: 14 }}
            >
              {mensaje.texto}
            </div>
          )}

          <form onSubmit={handleLogin} className="form-grid" style={{ gridTemplateColumns: "1fr", marginTop: 16 }}>
            <div className="field">
              <label>Usuario</label>
              <input
                type="text"
                placeholder="Ej. encargado1 o conductor1"
                value={credentials.username}
                onChange={(e) => setCredentials({ ...credentials, username: e.target.value })}
                required
              />
            </div>
            <div className="field">
              <label>Contraseña</label>
              <input
                type="password"
                placeholder="••••••••"
                value={credentials.password}
                onChange={(e) => setCredentials({ ...credentials, password: e.target.value })}
                required
              />
            </div>
            <button type="submit" className="btn-primary" disabled={cargando}>
              {cargando ? "Verificando credenciales..." : "Iniciar sesión"}
            </button>
          </form>
        </section>
      </main>
    );
  }

  return (
    <main className={`app-shell ${esCabina ? "mode-cabina" : ""}`}>
      <header className="topbar">
        <div>
          <h1 className="brand-title">
            {esCabina ? "Cabina de Conductor — Frío-Austral" : "Frío-Austral Track — Centro de Operaciones"}
          </h1>
          <div className="session-meta">
            <span className="chip">{esCabina ? "MODO CABINA / ALTO CONTRASTE" : "BENTO OPS DARK"}</span>
            <span>Usuario: <strong>{usuario.username}</strong></span>
            <span>Rol: <strong>{usuario.rol}</strong></span>
            {usuario.sede_display && <span>Sede: <strong>{usuario.sede_display}</strong></span>}
          </div>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button onClick={() => cargarDatosOperacionales(filtrosViaje)} disabled={cargando}>
            {cargando ? "Actualizando..." : "Actualizar"}
          </button>
          <button onClick={handleLogout}>Cerrar sesión</button>
        </div>
      </header>

      {mensaje.texto && (
        <div className={`alert-banner ${mensaje.tipo === "error" ? "alert-error" : "alert-ok"}`}>
          {mensaje.texto}
        </div>
      )}

      {dashboard && (
        <section className="bento-grid">
          <div className="bento-card span-3">
            <div className="card-label">Vehículos disponibles</div>
            <div className="kpi-value">
              {dashboard.vehiculos.disponibles} / {dashboard.vehiculos.total_activos}
            </div>
            <div className="kpi-sub">
              Mant./Fuera: {dashboard.vehiculos.en_mantenimiento + dashboard.vehiculos.fuera_de_servicio}
            </div>
          </div>

          <div className="bento-card span-3">
            <div className="card-label">Viajes programados</div>
            <div className="kpi-value">{dashboard.viajes.programados}</div>
            <div className="kpi-sub">Listos para salida</div>
          </div>

          <div className="bento-card span-3">
            <div className="card-label">Viajes en curso</div>
            <div className="kpi-value">{dashboard.viajes.en_curso}</div>
            <div className="kpi-sub">Monitoreo activo en ruta</div>
          </div>

          <div className="bento-card span-3">
            <div className="card-label">Viajes finalizados</div>
            <div className="kpi-value">{dashboard.viajes.finalizados}</div>
            <div className="kpi-sub">Trazabilidad registrada</div>
          </div>

          {!esCabina && (
            <div className="bento-card span-12">
              <div className="card-label">Distribución operacional por sede</div>
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Sede</th>
                      <th>Vehículos disp.</th>
                      <th>Programados</th>
                      <th>En curso</th>
                      <th>Finalizados</th>
                    </tr>
                  </thead>
                  <tbody>
                    {dashboard.distribucion_por_sede.map((s) => (
                      <tr key={s.sede}>
                        <td><strong>{s.sede_nombre}</strong></td>
                        <td>{s.vehiculos_disponibles} / {s.vehiculos_total}</td>
                        <td>{s.viajes_programados}</td>
                        <td>{s.viajes_en_curso}</td>
                        <td>{s.viajes_finalizados}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </section>
      )}

      {usuario.rol !== "conductor" && (
        <section className="bento-card" style={{ marginBottom: 18 }}>
          <div className="card-label">Programación de viaje · Validación automática de reglas</div>
          <form onSubmit={handleCrearViaje} className="form-grid">
            <div className="field">
              <label>Código de viaje</label>
              <input
                placeholder="Ej. VJ-001"
                value={nuevoViaje.codigo}
                onChange={(e) => setNuevoViaje({ ...nuevoViaje, codigo: e.target.value })}
                required
              />
            </div>

            <div className="field">
              <label>Vehículo refrigerado</label>
              <select
                value={nuevoViaje.vehiculo}
                onChange={(e) => setNuevoViaje({ ...nuevoViaje, vehiculo: e.target.value })}
                required
              >
                <option value="">Selecciona vehículo</option>
                {vehiculos.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.codigo_interno} ({v.capacidad_max_kg} kg - {v.estado_disponibilidad_display})
                  </option>
                ))}
              </select>
            </div>

            <div className="field">
              <label>ID usuario conductor</label>
              <input
                type="number"
                placeholder="Ej. 3"
                value={nuevoViaje.conductor}
                onChange={(e) => setNuevoViaje({ ...nuevoViaje, conductor: e.target.value })}
                required
              />
            </div>

            <div className="field">
              <label>Ruta logística</label>
              <select
                value={nuevoViaje.ruta}
                onChange={(e) => setNuevoViaje({ ...nuevoViaje, ruta: e.target.value })}
                required
              >
                <option value="">Selecciona ruta</option>
                {rutas.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.codigo}: {r.origen} → {r.destino}
                  </option>
                ))}
              </select>
            </div>

            <div className="field">
              <label>Cargas asignadas (Ctrl/Cmd para varias)</label>
              <select
                multiple
                value={nuevoViaje.cargas}
                onChange={(e) =>
                  setNuevoViaje({
                    ...nuevoViaje,
                    cargas: Array.from(e.target.selectedOptions, (opt) => opt.value),
                  })
                }
                style={{ minHeight: 74 }}
              >
                {cargas.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.codigo} - {c.tipo_producto} ({c.peso_kg} kg)
                  </option>
                ))}
              </select>
            </div>

            <div className="field">
              <label>Salida programada</label>
              <input
                type="datetime-local"
                value={nuevoViaje.fecha_salida_programada}
                onChange={(e) =>
                  setNuevoViaje({ ...nuevoViaje, fecha_salida_programada: e.target.value })
                }
                required
              />
            </div>

            <div className="field">
              <label>Llegada estimada</label>
              <input
                type="datetime-local"
                value={nuevoViaje.fecha_llegada_estimada}
                onChange={(e) =>
                  setNuevoViaje({ ...nuevoViaje, fecha_llegada_estimada: e.target.value })
                }
                required
              />
            </div>

            <div className="field" style={{ justifyContent: "flex-end" }}>
              <label>&nbsp;</label>
              <button type="submit" className="btn-primary">Guardar viaje</button>
            </div>
          </form>
        </section>
      )}

      <section className="bento-card">
        <div className="card-label">
          {esCabina ? "Mis viajes asignados" : "Viajes e Historial Operacional"}
        </div>

        <div className="form-grid" style={{ marginBottom: 16 }}>
          <div className="field">
            <label>Estado</label>
            <select
              value={filtrosViaje.estado}
              onChange={(e) => setFiltrosViaje({ ...filtrosViaje, estado: e.target.value })}
            >
              <option value="">Todos los estados</option>
              <option value="programado">Programado</option>
              <option value="en_curso">En curso</option>
              <option value="finalizado">Finalizado</option>
              <option value="cancelado">Cancelado</option>
            </select>
          </div>

          <div className="field">
            <label>Sede</label>
            <select
              value={filtrosViaje.sede}
              onChange={(e) => setFiltrosViaje({ ...filtrosViaje, sede: e.target.value })}
            >
              <option value="">Todas las sedes</option>
              <option value="puerto_montt">Puerto Montt</option>
              <option value="castro">Castro</option>
              <option value="punta_arenas">Punta Arenas</option>
            </select>
          </div>

          <div className="field">
            <label>Desde</label>
            <input
              type="date"
              value={filtrosViaje.fecha_desde}
              onChange={(e) => setFiltrosViaje({ ...filtrosViaje, fecha_desde: e.target.value })}
            />
          </div>

          <div className="field">
            <label>Hasta</label>
            <input
              type="date"
              value={filtrosViaje.fecha_hasta}
              onChange={(e) => setFiltrosViaje({ ...filtrosViaje, fecha_hasta: e.target.value })}
            />
          </div>

          <div className="field" style={{ justifyContent: "flex-end" }}>
            <label>&nbsp;</label>
            <button onClick={() => cargarDatosOperacionales(filtrosViaje)}>Aplicar filtros</button>
          </div>
        </div>

        {esCabina ? (
          <div className="cabina-list">
            {viajes.length === 0 && (
              <div className="cabina-item">
                <div className="cabina-meta">No hay viajes asignados con los filtros actuales.</div>
              </div>
            )}
            {viajes.map((v) => (
              <div key={v.id} className="cabina-item">
                <div className="cabina-item-top">
                  <span className="cabina-code">{v.codigo} · {v.ruta_codigo}</span>
                  <span className={`status-badge st-${v.estado}`}>{v.estado_display}</span>
                </div>
                <div className="cabina-meta">
                  Vehículo: <strong>{v.vehiculo_codigo}</strong> | Carga: <strong>{v.peso_total_cargas_kg} kg</strong>
                </div>
                <div className="cabina-actions">
                  {v.estado === "programado" && (
                    <button className="btn-primary" onClick={() => handleCambiarEstado(v.id, "en_curso")}>
                      Iniciar viaje
                    </button>
                  )}
                  {v.estado === "en_curso" && (
                    <button className="btn-primary" onClick={() => handleCambiarEstado(v.id, "finalizado")}>
                      Finalizar viaje
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Código</th>
                  <th>Vehículo</th>
                  <th>Conductor</th>
                  <th>Ruta</th>
                  <th>Peso cargas</th>
                  <th>Estado</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {viajes.map((v) => (
                  <tr key={v.id}>
                    <td><strong>{v.codigo}</strong></td>
                    <td>{v.vehiculo_codigo}</td>
                    <td>{v.conductor_username}</td>
                    <td>{v.ruta_codigo}</td>
                    <td>{v.peso_total_cargas_kg} kg</td>
                    <td>
                      <span className={`status-badge st-${v.estado}`}>{v.estado_display}</span>
                    </td>
                    <td style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                      {v.estado === "programado" && (
                        <>
                          <button className="btn-primary" onClick={() => handleCambiarEstado(v.id, "en_curso")}>
                            Iniciar
                          </button>
                          <button className="btn-danger" onClick={() => handleCambiarEstado(v.id, "cancelado")}>
                            Cancelar
                          </button>
                        </>
                      )}
                      {v.estado === "en_curso" && (
                        <button className="btn-primary" onClick={() => handleCambiarEstado(v.id, "finalizado")}>
                          Finalizar
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  );
}