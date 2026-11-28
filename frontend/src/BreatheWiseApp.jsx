import { useEffect, useRef, useState } from 'react'
import { BrowserRouter, NavLink, Navigate, Route, Routes, useNavigate } from 'react-router-dom'
import axios from 'axios'
import {
  Activity, ArrowRight, Bot, Check, ChevronDown, CloudSun, Eye, EyeOff,
  Heart, Leaf, LayoutDashboard, LocateFixed, LogOut, MapPin, Menu, MessageCircle, Moon,
  Plus, Search, Settings as SettingsIcon, ShieldCheck, Sparkles, Sun, Trash2, Users, Wind, X,
} from 'lucide-react'
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from 'recharts'
import { CircleMarker, MapContainer, TileLayer, useMapEvents } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import './App.css'
import './BreatheWiseApp.css'

const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:5000/api', timeout: 15000 })
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('breathewise_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

function getLocationStorageKey() {
  try {
    const user = JSON.parse(localStorage.getItem('breathewise_user') || 'null')
    return user?.id ? `breathewise_location_${user.id}` : null
  } catch {
    return null
  }
}

function getLocation() {
  const storageKey = getLocationStorageKey()
  if (!storageKey) return null
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey) || 'null')
    if (saved && saved.lat != null && saved.lon != null && Number.isFinite(Number(saved.lat)) && Number.isFinite(Number(saved.lon))) return saved
  } catch {
    localStorage.removeItem(storageKey)
  }
  try {
    const user = JSON.parse(localStorage.getItem('breathewise_user') || 'null')
    if (user?.city && user.latitude != null && user.longitude != null && Number.isFinite(Number(user.latitude)) && Number.isFinite(Number(user.longitude))) {
      return {
        name: user.city,
        city: user.city,
        lat: Number(user.latitude),
        lon: Number(user.longitude),
      }
    }
  } catch {
    localStorage.removeItem('breathewise_user')
  }
  return null
}

function useLocation() {
  const [location, setLocation] = useState(getLocation)
  useEffect(() => {
    const update = () => setLocation(getLocation())
    window.addEventListener('breathewise-location-change', update)
    window.addEventListener('storage', update)
    return () => {
      window.removeEventListener('breathewise-location-change', update)
      window.removeEventListener('storage', update)
    }
  }, [])
  return [location, async (next) => {
    const storageKey = getLocationStorageKey()
    if (!storageKey) throw new Error('Sign in before saving a selected location.')
    await api.post('/locations/saved', {
      label: next.city || next.name,
      city: next.city || next.name,
      region: next.region || '',
      country: next.country || '',
      latitude: next.lat,
      longitude: next.lon,
      is_default: true,
    })
    localStorage.setItem(storageKey, JSON.stringify(next))
    try {
      const user = JSON.parse(localStorage.getItem('breathewise_user') || '{}')
      localStorage.setItem('breathewise_user', JSON.stringify({
        ...user,
        city: next.name,
        latitude: next.lat,
        longitude: next.lon,
      }))
    } catch {
      throw new Error('Selected location was saved, but the local profile could not be updated.')
    }
    setLocation(next)
    window.dispatchEvent(new Event('breathewise-location-change'))
  }]
}

function errorText(error) {
  return error?.response?.data?.error || error?.response?.data?.message || error?.message || 'Something went wrong. Please try again.'
}

function aqiInfo(value) {
  if (value == null) return { label: 'Unavailable', color: '#819088', guidance: 'Air quality readings are currently unavailable.' }
  if (value <= 50) return { label: 'Good', color: '#38845c', guidance: 'Air quality is considered satisfactory for most people.' }
  if (value <= 100) return { label: 'Moderate', color: '#b69626', guidance: 'Most people can continue usual activities; sensitive people may prefer lighter exertion.' }
  if (value <= 150) return { label: 'Unhealthy for sensitive groups', color: '#d1812e', guidance: 'Sensitive groups should consider reducing prolonged or heavy outdoor exertion.' }
  if (value <= 200) return { label: 'Unhealthy', color: '#cc5754', guidance: 'Consider limiting prolonged outdoor exertion and follow local public-health advice.' }
  if (value <= 300) return { label: 'Very unhealthy', color: '#9659a9', guidance: 'Reduce outdoor exertion and follow current local public-health guidance.' }
  return { label: 'Hazardous', color: '#8b394d', guidance: 'Avoid strenuous outdoor activity and follow official local health advisories.' }
}

function PageTitle({ eyebrow, title, subtitle, action }) {
  return <div className="page-heading"><div><p className="eyebrow">{eyebrow}</p><h1>{title}</h1>{subtitle && <p className="subtitle">{subtitle}</p>}</div>{action}</div>
}

function Notice({ children, tone = 'info' }) {
  if (!children) return null
  return <div className={`notice notice-${tone}`} role={tone === 'error' ? 'alert' : 'status'}>{children}</div>
}

function Loading({ label = 'Loading your information...' }) {
  return <div className="loading"><span className="spinner" /><span>{label}</span></div>
}

function LocationPicker({ value, onSelect, onClear, compact = false }) {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const [searching, setSearching] = useState(false)

  useEffect(() => {
    if (query.trim().length < 2) {
      setResults([])
      setError('')
      setSearching(false)
      return undefined
    }
    let active = true
    setSearching(true)
    const timer = setTimeout(async () => {
      try {
        const response = await api.get('/locations/search', { params: { q: query.trim(), count: 7 } })
        if (active) {
          setResults(response.data.results || [])
          setError(response.data.error || response.data.message || '')
        }
      } catch (requestError) {
        if (active) setError(errorText(requestError))
      } finally {
        if (active) setSearching(false)
      }
    }, 350)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [query])

  const select = async (item) => {
    const next = {
      name: item.display_name || [item.name, item.region, item.country].filter(Boolean).join(', '),
      city: item.name || '',
      region: item.region || '',
      country: item.country || '',
      lat: Number(item.latitude),
      lon: Number(item.longitude),
      timezone: item.timezone || 'auto',
    }
    if (!Number.isFinite(next.lat) || !Number.isFinite(next.lon)) {
      setError('The location provider did not return valid coordinates for this city.')
      return
    }
    try {
      await onSelect(next)
    } catch (selectionError) {
      setError(errorText(selectionError))
      return
    }
    setQuery('')
    setOpen(false)
    setResults([])
    setError('')
  }

  const locate = () => {
    setError('')
    if (!navigator.geolocation) {
      setError('This browser does not support location access.')
      return
    }
    navigator.geolocation.getCurrentPosition(async ({ coords }) => {
      try {
        const response = await api.get('/locations/reverse', { params: { lat: coords.latitude, lon: coords.longitude } })
        const data = response.data
        await onSelect({
          name: data.display_name || data.name,
          city: data.name || 'Current location',
          region: data.region || '',
          country: data.country || '',
          lat: coords.latitude,
          lon: coords.longitude,
        })
      } catch (requestError) {
        setError(errorText(requestError))
      }
    }, (geoError) => {
      setError(geoError.code === 1 ? 'Location permission was denied. Search for a city instead.' : 'Unable to determine your current location.')
    }, { enableHighAccuracy: false, timeout: 10000 })
  }

  return <div className={`location-picker ${compact ? 'location-picker-compact' : ''}`}>
    <div className="search-field">
      <Search size={16} aria-hidden="true" />
      <input aria-label="Search a city" value={query} onFocus={() => setOpen(true)} onChange={(event) => { setQuery(event.target.value); setOpen(true); setError(''); onClear?.() }} placeholder={compact ? 'Change location' : 'Search any city'} />
      <button type="button" className="location-current" title="Use my current location" onClick={locate}><LocateFixed size={17} /></button>
    </div>
    {open && query.trim().length >= 2 && <div className="search-results">
      {results.map((item) => <button type="button" key={item.id || `${item.name}-${item.latitude}`} onClick={() => select(item)}>
        <MapPin size={15} /><span>{item.display_name || item.name}<small>{Number(item.latitude).toFixed(3)}, {Number(item.longitude).toFixed(3)}</small></span>
      </button>)}
      {!results.length && searching && <p className="search-empty">Searching locations...</p>}
      {!results.length && !searching && error && <p className="search-error">{error}</p>}
    </div>}
    {value && !compact && <div className="location-coordinates"><MapPin size={13} />{value.name} <span>{Number(value.lat).toFixed(4)}, {Number(value.lon).toFixed(4)}</span></div>}
  </div>
}

function LocationPrompt({ onSelect }) {
  return <section className="card location-prompt">
    <MapPin size={24} />
    <div><h2>Select a location to continue</h2><p>Search for a city or use your current location. Environmental data and recommendations stay unavailable until a location is selected.</p></div>
    <LocationPicker onSelect={onSelect} />
  </section>
}

function AuthPage({ initialRegister = false }) {
  const [register, setRegister] = useState(initialRegister)
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [selectedCity, setSelectedCity] = useState(null)
  const [error, setError] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  useEffect(() => setRegister(initialRegister), [initialRegister])

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      if (register && !selectedCity) {
        setError('Search for and select a city from the location results before creating your account.')
        setLoading(false)
        return
      }
      const payload = register
        ? { ...form, city: selectedCity.name, latitude: selectedCity.lat, longitude: selectedCity.lon }
        : form
      const response = await api.post(register ? '/auth/register' : '/auth/login', payload)
      localStorage.setItem('breathewise_token', response.data.access_token)
      const user = response.data.user || {}
      const defaultLocation = response.data.saved_locations?.find((item) => item.is_default)
      if (defaultLocation && (user.latitude == null || user.longitude == null)) {
        user.city = defaultLocation.city
        user.latitude = defaultLocation.latitude
        user.longitude = defaultLocation.longitude
      }
      localStorage.setItem('breathewise_user', JSON.stringify(user))
      if (user.id && user.latitude != null && user.longitude != null && Number.isFinite(Number(user.latitude)) && Number.isFinite(Number(user.longitude))) {
        const location = {
          name: user.city,
          city: user.city,
          lat: Number(user.latitude),
          lon: Number(user.longitude),
        }
        localStorage.setItem(`breathewise_location_${user.id}`, JSON.stringify(location))
      }
      navigate('/dashboard')
    } catch (requestError) {
      setError(errorText(requestError))
    } finally {
      setLoading(false)
    }
  }

  return <div className="auth-page">
    <section className="auth-visual">
      <div className="auth-visual-top"><div className="auth-logo"><div className="auth-brand-mark"><Leaf size={22} /></div><div><strong>BreatheWise</strong><span>Urban Air Quality Assistant</span></div></div></div>
      <div className="auth-story"><p className="auth-kicker"><Sparkles size={13} /> YOUR DAILY AIR GUIDE</p><h1>Breathe smarter.<br /><em>Live healthier.</em></h1><p>Environmental model forecasts, available station observations, personalized guidance, and smarter choices for a cleaner tomorrow.</p>
        <div className="auth-benefits"><span><Check size={14} /> Location AQI insights</span><span><Check size={14} /> Personalized guidance</span><span><Check size={14} /> Family-friendly plans</span></div>
        <div className="air-preview"><div className="preview-head"><span>Air quality, made personal</span><span className="preview-live"><i />Provider status shown in app</span></div><div className="preview-body"><div className="preview-aqi"><strong>◎</strong><span>DATA STATUS</span></div><div><b>Know before you go</b><p>Environmental insights for your household</p></div></div><div className="preview-metrics"><div><span>Air quality</span><strong>Open-Meteo</strong></div><div><span>Personalized</span><strong>AI guidance</strong></div><div><span>Built for</span><strong>Every family</strong></div></div></div>
      </div>
      <div className="auth-visual-footer"><ShieldCheck size={16} /><span>Your health and location data stay private</span></div>
    </section>
    <section className="auth-panel"><div className="auth-form-wrap">
      <div className="auth-mobile-brand"><div className="auth-brand-mark"><Leaf size={20} /></div><strong>BreatheWise</strong></div>
      <p className="auth-form-kicker">{register ? 'START YOUR HEALTHY JOURNEY' : 'WELCOME BACK'}</p><h2>{register ? 'Create your account' : 'Sign in to your account'}</h2><p className="auth-subtitle">{register ? 'Get personalized air quality guidance for you and your family.' : 'Continue to your environmental dashboard for your selected location.'}</p>
      <form className="auth-form" onSubmit={submit}>
        {register && <label><span>Full name</span><input required autoComplete="name" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="Enter your full name" /></label>}
        <label><span>Email address</span><input required type="email" autoComplete="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} placeholder="you@example.com" /></label>
        <label><span>Password</span><div className="password-field"><input required type={showPassword ? 'text' : 'password'} autoComplete={register ? 'new-password' : 'current-password'} value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} placeholder={register ? 'Create a strong password' : 'Enter your password'} /><button type="button" onClick={() => setShowPassword(!showPassword)} aria-label={showPassword ? 'Hide password' : 'Show password'}>{showPassword ? <EyeOff size={18} /> : <Eye size={18} />}</button></div></label>
        {register && <div className="auth-city-field"><span>Home city</span><LocationPicker value={selectedCity} onSelect={setSelectedCity} onClear={() => setSelectedCity(null)} /><small>Select a result to verify the city coordinates used for local data.</small></div>}
        {!register && <div className="auth-options"><label className="remember"><input type="checkbox" /><span>Remember me</span></label><span className="text-button">Your account is protected with secure sign-in</span></div>}
        <button className="auth-submit" type="submit" disabled={loading}>{loading ? (register ? 'Creating account...' : 'Signing in...') : <><span>{register ? 'Create account' : 'Sign in'}</span><ArrowRight size={18} /></>}</button>
        {error && <div className="form-error"><span>!</span>{error}</div>}
      </form>
      <div className="auth-switch">{register ? 'Already have an account?' : 'New to BreatheWise?'} <button type="button" onClick={() => { setError(''); setRegister(!register); navigate(register ? '/login' : '/register') }}>{register ? 'Sign in' : 'Create account'}</button></div>
    </div></section>
  </div>
}

function AppShell() {
  const [dark, setDark] = useState(localStorage.getItem('theme') === 'dark')
  const [mobile, setMobile] = useState(false)
  const navigate = useNavigate()
  const [user] = useState(() => {
    try { return JSON.parse(localStorage.getItem('breathewise_user') || '{}') } catch { return {} }
  }, [])
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light'
    localStorage.setItem('theme', dark ? 'dark' : 'light')
  }, [dark])
  const logout = async () => {
    try { await api.post('/auth/logout') } catch { /* local token removal still ends this client session */ }
    localStorage.removeItem('breathewise_token')
    localStorage.removeItem('breathewise_user')
    navigate('/login')
  }
  const links = [
    ['/dashboard', LayoutDashboard, 'Dashboard'], ['/planner', Activity, 'Daily Planner'],
    ['/indoor', Wind, 'Indoor Air'], ['/sustainable', Leaf, 'Sustainable Living'],
    ['/assistant', Bot, 'AI Assistant'], ['/impact', Heart, 'Impact Tracker'],
    ['/family', Users, 'Family Profiles'], ['/location', MapPin, 'Locations'], ['/settings', SettingsIcon, 'Settings'],
  ]
  return <div className="app-shell">
    <aside className={`sidebar ${mobile ? 'open' : ''}`}>
      <div className="brand"><div className="brand-mark"><Leaf size={20} /></div><div><strong>BreatheWise</strong><span>Urban Air Assistant</span></div><button className="icon-btn close-menu" onClick={() => setMobile(false)}><X size={18} /></button></div>
      <nav>{links.map(([path, Icon, label]) => <NavLink key={path} to={path} onClick={() => setMobile(false)}><Icon size={18} /><span>{label}</span></NavLink>)}</nav>
      <div className="sidebar-footer"><div className="avatar">{(user.name || 'G').charAt(0).toUpperCase()}</div><div><strong>{user.name || 'Guest'}</strong><span>{user.email || 'Your BreatheWise account'}</span></div><button className="icon-btn" title="Sign out" onClick={logout}><LogOut size={17} /></button></div>
    </aside>
    {mobile && <button className="overlay" aria-label="Close navigation" onClick={() => setMobile(false)} />}
    <main><header className="topbar"><button className="icon-btn menu-btn" aria-label="Open navigation" onClick={() => setMobile(true)}><Menu size={20} /></button><div className="global-search"><Leaf size={16} /><span>Breathe smarter. Live healthier.</span></div><div className="top-actions"><button className="icon-btn" aria-label="Toggle color theme" onClick={() => setDark(!dark)}>{dark ? <Sun size={18} /> : <Moon size={18} />}</button><NavLink className="topbar-account" to="/settings">{user.name || 'My account'}<ChevronDown size={14} /></NavLink></div></header>
      <div className="page"><Routes>
        <Route path="dashboard" element={<DashboardPage user={user} />} /><Route path="planner" element={<PlannerPage />} />
        <Route path="indoor" element={<IndoorPage />} /><Route path="sustainable" element={<SustainablePage />} />
        <Route path="assistant" element={<AssistantPage />} /><Route path="impact" element={<ImpactPage />} />
        <Route path="family" element={<FamilyPage />} /><Route path="location" element={<LocationsPage />} />
        <Route path="settings" element={<SettingsPage />} /><Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes></div>
    </main>
  </div>
}

function DashboardPage({ user }) {
  const [location, setLocation] = useLocation()
  const [data, setData] = useState(null)
  const [plan, setPlan] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    if (!location) {
      setData(null)
      setPlan(null)
      setLoading(false)
      setError('')
      return undefined
    }
    let active = true
    setLoading(true)
    setError('')
    Promise.all([
      api.get('/environment/overview', { params: { lat: location.lat, lon: location.lon } }),
      api.post('/ai/daily-routine', { lat: location.lat, lon: location.lon, location_name: location.name }),
    ]).then(([environment, recommendations]) => {
      if (active) {
        setData(environment.data)
        setPlan(recommendations.data)
      }
    }).catch((requestError) => { if (active) setError(errorText(requestError)) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [location])

  const aq = data?.air_quality?.current || {}
  const cpcb = data?.air_quality?.cpcb_aqi || {}
  const weather = data?.weather?.current || {}
  const meta = aqiInfo(aq.us_aqi)
  const forecast = (data?.air_quality?.forecast_24h || []).map((item) => ({
    ...item, time: item.time?.slice(11, 16) || item.hour_label,
  }))
  const recommendations = ['morning', 'afternoon', 'evening', 'night'].flatMap((period) =>
    (plan?.plan?.[period] || []).slice(0, 1).map((item) => ({ ...item, period })),
  ).slice(0, 3)

  return <>
    <PageTitle eyebrow="YOUR ENVIRONMENT, AT A GLANCE" title={`Good ${new Date().getHours() < 12 ? 'morning' : new Date().getHours() < 17 ? 'afternoon' : 'evening'}, ${user.name?.split(' ')[0] || 'there'}`}
      subtitle="A clearer picture of the air around you." action={<LocationPicker value={location} onSelect={setLocation} compact />} />
    <Notice tone="error">{error}</Notice>
    {!location ? <LocationPrompt onSelect={setLocation} /> : loading ? <Loading label="Retrieving environmental data from configured providers..." /> : <>
      <div className="dashboard-grid">
        <section className="card aq-card">
          <div className="card-head"><div><span className="card-label">CURRENT AIR QUALITY</span><div className="location-line"><MapPin size={14} />{location.name}</div></div><span className="data-badge">{data?.air_quality?.data_type === 'model_forecast' ? 'Model estimate · not a live station reading' : 'Air-quality data unavailable'}</span></div>
          <div className="aq-content"><div className="aq-gauge" style={{ '--aq': meta.color }}><strong>{aq.us_aqi ?? '—'}</strong><span>US AQI</span></div><div className="aq-status"><span className="status-dot" style={{ background: meta.color }}>{meta.label}</span><p>{meta.guidance}</p></div></div>
          <div className="pollutants">{[['PM2.5', aq.pm2_5, 'µg/m³'], ['PM10', aq.pm10, 'µg/m³'], ['O₃', aq.ozone, 'µg/m³'], ['NO₂', aq.nitrogen_dioxide, 'µg/m³']].map(([label, value, unit]) => <div key={label}><span>{label}</span><strong>{typeof value === 'number' ? value.toFixed(1) : '—'} <small>{unit}</small></strong></div>)}</div>
          <div className="source">AQI standard: US EPA AQI · {data?.air_quality?.last_updated ? `Model timestamp ${data.air_quality.last_updated.replace('T', ' ')} ${data.air_quality.timezone || ''} (${data.air_quality.freshness?.status || 'freshness unknown'})` : 'Timestamp unavailable'}<br />Open-Meteo CAMS model estimates are forecasts, not direct ground measurements. The US EPA scale is not India’s CPCB AQI.</div>
        </section>
        <section className="card aq-card">
          <div className="card-head"><div><span className="card-label">INDIAN AQI</span><div className="location-line"><MapPin size={14} />CPCB National AQI</div></div><span className="data-badge">{cpcb.available ? 'CPCB station calculation' : 'CPCB unavailable'}</span></div>
          <div className="aq-content"><div className="aq-gauge" style={{ '--aq': cpcb.color || '#808080' }}><strong>{cpcb.available ? cpcb.aqi : '—'}</strong><span>CPCB AQI</span></div><div className="aq-status"><span className="status-dot" style={{ background: cpcb.color || '#808080' }}>{cpcb.category || 'Unavailable'}</span><p>{cpcb.health_implication || 'No CPCB-quality ground station data available.'}</p></div></div>
          <div className="pollutants">{[['PM2.5', aq.pm2_5, 'µg/m³'], ['PM10', aq.pm10, 'µg/m³'], ['NO₂', aq.nitrogen_dioxide, 'µg/m³'], ['SO₂', aq.sulphur_dioxide, 'µg/m³'], ['O₃', aq.ozone, 'µg/m³'], ['CO', aq.carbon_monoxide, 'µg/m³']].map(([label, value, unit]) => <div key={label}><span>{label}</span><strong>{typeof value === 'number' ? value.toFixed(1) : '—'} <small>{unit}</small></strong></div>)}</div>
          <div className="source">Calculation standard: CPCB National AQI (all 8 pollutants supported where measured).<br />{cpcb.station ? `Station: ${cpcb.station.name} · ${cpcb.station.provider} · ${cpcb.station.last_updated || 'timestamp unavailable'}` : (cpcb.warnings?.join(' ') || 'Open-Meteo values are model estimates and cannot establish an official CPCB station AQI.')}</div>
        </section>
        <section className="card weather-card"><div className="card-head"><span className="card-label">LOCAL WEATHER</span><CloudSun size={19} /></div><div className="temperature">{weather.temperature_c != null ? Math.round(weather.temperature_c) : '—'}<small>°C</small></div><p className="weather-desc">{weather.weather_description || (data?.weather?.available === false ? data.weather.error : 'Conditions unavailable')}</p><div className="weather-details"><div><span>Humidity</span><strong>{weather.humidity_percent ?? '—'}{weather.humidity_percent != null ? '%' : ''}</strong></div><div><span>Wind</span><strong>{weather.wind_speed_kmh ?? '—'}{weather.wind_speed_kmh != null ? ' km/h' : ''}</strong></div></div>        <div className="source">{data?.weather?.source_attribution || 'Open-Meteo Weather Forecast API'} · {data?.weather?.last_updated ? `model timestamp ${data.weather.last_updated} ${data.weather.timezone || ''} (${data.weather.freshness?.status || 'freshness unknown'})` : 'timestamp unavailable'}</div></section>
      </div>
      <div className="dashboard-lower">
        <section className="card chart-card"><div className="card-head"><div><span className="card-label">AIR QUALITY OUTLOOK</span><p>Hourly forecast · US AQI</p></div><span className="chart-period">Next 24 hours</span></div>
          {forecast.length ? <div className="chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={forecast}><defs><linearGradient id="aqiFill" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#4e9d78" stopOpacity={0.25} /><stop offset="95%" stopColor="#4e9d78" stopOpacity={0} /></linearGradient></defs><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="time" tickLine={false} minTickGap={24} /><YAxis tickLine={false} width={34} /><Tooltip /><Area type="monotone" dataKey="us_aqi" name="US AQI" stroke="#2d8060" fill="url(#aqiFill)" strokeWidth={2} connectNulls /></AreaChart></ResponsiveContainer></div> : <div className="empty-state">Air-quality forecast is unavailable for this location right now.</div>}
        </section>
        <section className="card recommendation-panel"><div className="card-head"><div><span className="card-label">TODAY, MADE PERSONAL</span><p>AI routine using current conditions</p></div><Bot size={19} /></div>
          {plan?.status_message && <small className="source">{plan.status_message}</small>}
          {recommendations.length ? recommendations.map((item, index) => <div className="dashboard-tip" key={`${item.period}-${index}`}><span className="tip-time">{item.period}</span><strong>{item.suggested_action}</strong><p>{item.reason}</p></div>) : <div className="empty-state">A personalized routine will appear when recommendation data is available.</div>}
          <NavLink className="inline-link" to="/planner">Open your full daily plan <ArrowRight size={15} /></NavLink>
        </section>
      </div>
      <section className="card chart-card particulate-chart"><div className="card-head"><div><span className="card-label">PARTICULATE MATTER FORECAST</span><p>Hourly PM2.5 and PM10 · µg/m³</p></div><span className="chart-period">Forecast, not station readings</span></div>
        {forecast.length ? <div className="chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={forecast}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="time" tickLine={false} minTickGap={24} /><YAxis tickLine={false} width={34} /><Tooltip /><Line type="monotone" dataKey="pm2_5" name="PM2.5 (µg/m³)" stroke="#39805a" strokeWidth={2} dot={false} connectNulls /><Line type="monotone" dataKey="pm10" name="PM10 (µg/m³)" stroke="#d09c3e" strokeWidth={2} dot={false} connectNulls /></LineChart></ResponsiveContainer></div> : <div className="empty-state">Particulate forecasts are unavailable for this location right now.</div>}
      </section>
      {data?.monitoring_stations && <section className="source-stations"><span className="card-label">GROUND STATION OBSERVATIONS</span><p>{data.monitoring_stations.message || 'Station availability could not be confirmed.'}</p>{data.monitoring_stations.stations?.map((station) => <div className="station-group" key={station.id}><strong>{station.name}</strong><small>{station.locality}{station.distance_m != null ? ` · ${Math.round(station.distance_m)} m away` : ''} · {station.observation_status?.replaceAll('_', ' ') || 'observation status unavailable'}</small>{station.latest_measurements?.filter((measurement) => measurement.value != null).map((measurement, index) => <div className="station-measurement" key={`${measurement.parameter}-${measurement.measured_at}-${index}`}><strong>{measurement.parameter}</strong><span>{measurement.value} {measurement.unit || ''}</span><small>{measurement.measured_at ? `${measurement.measured_at} UTC` : 'Timestamp unavailable'} · {measurement.freshness || 'freshness unknown'} · {measurement.source_attribution}</small></div>)}</div>)}</section>}
    </>}
  </>
}

function PlannerPage() {
  const [location, setLocation] = useLocation()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const generate = async () => {
    if (!location) return
    setLoading(true); setError(''); setData(null)
    try {
      const response = await api.post('/ai/daily-routine', { lat: location.lat, lon: location.lon, location_name: location.name })
      setData(response.data)
    } catch (requestError) { setError(errorText(requestError)) } finally { setLoading(false) }
  }
  useEffect(() => { if (location) generate() }, [location])
  const periods = [
    ['morning', 'Morning', 'Start the day informed'], ['afternoon', 'Afternoon', 'Plan around changing conditions'],
    ['evening', 'Evening', 'Choose a comfortable wind-down'], ['night', 'Night', 'Set up a healthier home'],
  ]
  return <>
    <PageTitle eyebrow="PERSONALIZED GUIDE" title="Your daily air plan" subtitle={location ? `Conditions and routine for ${location.name}` : 'Choose a location before generating a plan.'} action={<button className="primary" onClick={generate} disabled={loading || !location}>{loading ? 'Updating plan...' : 'Refresh plan'}</button>} />
    <Notice tone="error">{error}</Notice>
    {!location ? <LocationPrompt onSelect={setLocation} /> : loading && !data ? <Loading label="Generating a plan from current conditions..." /> : data && <>
      <Notice><Sparkles size={16} />{data.status_message}</Notice>
      <section className="card planner-summary"><div><span className="card-label">TODAY'S CONTEXT</span><h2>{data.plan?.summary || 'A plan shaped around current conditions'}</h2></div><div className="planner-location"><MapPin size={16} />{location.name}</div></section>
      <div className="timeline">{periods.map(([key, title, subtitle], index) => <section className="timeline-row" key={key}><div className="timeline-marker"><span>{String(index + 1).padStart(2, '0')}</span></div><div className="timeline-content"><div className="timeline-title"><div><p className="eyebrow">{title.toUpperCase()}</p><h2>{subtitle}</h2></div><span className="timeline-time">{['6:00–11:00', '11:00–16:00', '16:00–20:00', '20:00 onward'][index]}</span></div>
        {(data.plan?.[key] || []).length ? data.plan[key].map((item, itemIndex) => <article className="card timeline-card" key={`${key}-${itemIndex}`}><div className="recommendation-top"><h3>{item.suggested_action}</h3><span className={`priority priority-${String(item.priority || 'medium').toLowerCase()}`}>{item.priority || 'Priority'}</span></div><p>{item.reason}</p><div className="benefit-grid"><div><span>Expected benefit</span><strong>{item.expected_benefit}</strong></div><div><span>Alternative</span><strong>{item.alternative_action}</strong></div></div></article>) : <div className="empty-state">No recommendations available for this time of day.</div>}</div></section>)}</div>
      {data.plan?.family_notes?.length > 0 && <section className="card family-notes"><h3>Family notes</h3>{data.plan.family_notes.map((note, index) => <p key={index}>{typeof note === 'string' ? note : JSON.stringify(note)}</p>)}</section>}
    </>}
  </>
}

function IndoorPage() {
  const [location, setLocation] = useLocation()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [home, setHome] = useState({ purifier_available: false, ventilation_type: 'natural_windows' })
  const generate = async () => {
    if (!location) return
    setLoading(true); setError(''); setData(null)
    try {
      const response = await api.post('/ai/indoor-advisor', { ...home, lat: location.lat, lon: location.lon, location_name: location.name })
      setData(response.data)
    } catch (requestError) { setError(errorText(requestError)) } finally { setLoading(false) }
  }
  useEffect(() => { if (location) generate() }, [location])
  const quickGuides = [
    ['HEPA filtration', 'Choose a properly sized mechanical HEPA purifier for the room. Avoid devices that intentionally generate ozone.'],
    ['Ventilation timing', 'Use current local air-quality information to choose when to ventilate; a single reading does not identify a daily low-pollution window.'],
    ['Dust control', 'Damp-dust and wet-mop regularly. Dry sweeping can resuspend settled particles.'],
    ['Indoor sources', 'Avoid smoking, incense, and other combustion indoors; use kitchen exhaust when cooking.'],
  ]
  return <>
    <PageTitle eyebrow="HOME HEALTH" title="Indoor air advisor" subtitle={location ? `Practical steps tailored to outdoor conditions in ${location.name}` : 'Choose a location to tailor guidance using current outdoor conditions.'} />
    <Notice tone="error">{error}</Notice>
    {!location ? <LocationPrompt onSelect={setLocation} /> : <>
    <section className="card home-profile"><div><span className="card-label">PERSONALIZE YOUR HOME ADVICE</span><p>Adjust these details to tailor your plan.</p></div><label className="toggle-row"><input type="checkbox" checked={home.purifier_available} onChange={(event) => setHome({ ...home, purifier_available: event.target.checked })} /><span>We have an air purifier</span></label><label className="field-inline">Ventilation<select value={home.ventilation_type} onChange={(event) => setHome({ ...home, ventilation_type: event.target.value })}><option value="natural_windows">Openable windows</option><option value="mechanical">Mechanical ventilation</option><option value="mixed">Mixed ventilation</option><option value="limited">Limited ventilation</option></select></label><button className="secondary" onClick={generate} disabled={loading}>{loading ? 'Updating...' : 'Get tailored advice'}</button></section>
    <div className="indoor-hero"><div><span className="card-label">YOUR INDOOR AIR PLAN</span><h2>{data?.advice?.overview || 'Simple steps can help reduce particles and indoor pollution sources.'}</h2><p>{data?.status_message || 'Use practical source control and filtration. Outdoor readings do not measure indoor air.'}</p></div><div className="indoor-hero-icon"><Wind size={38} /></div></div>
    <div className="indoor-grid">{quickGuides.map(([title, detail], index) => <article className="card advice-card" key={title}><span className="advice-index">0{index + 1}</span><h3>{title}</h3><p>{detail}</p></article>)}</div>
    {loading && !data ? <Loading label="Preparing personalized indoor guidance..." /> : data?.advice?.recommendations?.length > 0 && <section className="section-block"><div className="section-heading"><div><p className="eyebrow">PERSONALIZED RECOMMENDATIONS</p><h2>Small changes, clearer spaces</h2></div><span className="data-badge"><Sparkles size={13} />{data.source || 'AI guidance'}</span></div><div className="indoor-grid">{data.advice.recommendations.map((item, index) => <article className="card advice-card ai-advice-card" key={`${item.topic}-${index}`}><span className={`priority priority-${String(item.priority || 'medium').toLowerCase()}`}>{item.priority || 'Tip'}</span><h3>{item.topic}</h3><p>{item.action}</p><div className="why-box"><strong>Why it helps</strong><span>{item.why_useful}</span></div></article>)}</div></section>}
    {data?.advice?.safety_notes?.length > 0 && <Notice>{data.advice.safety_notes.join(' ')}</Notice>}
    </>}
  </>
}

function SustainablePage() {
  const [location, setLocation] = useLocation()
  const [distance, setDistance] = useState('')
  const [baseline, setBaseline] = useState('petrol_car_solo')
  const [data, setData] = useState(null)
  const [tips, setTips] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [logged, setLogged] = useState('')
  const calculationId = useRef(0)
  const calculate = async () => {
    const requestId = ++calculationId.current
    if (!location || !distance || Number(distance) <= 0) {
      setData(null)
      setLoading(false)
      return
    }
    setLoading(true); setError(''); setData(null)
    try {
      const response = await api.post('/sustainability/compare', { distance_km: Number(distance), baseline_mode: baseline, lat: location.lat, lon: location.lon, location_name: location.name })
      if (requestId === calculationId.current) setData(response.data)
    } catch (requestError) {
      if (requestId === calculationId.current) setError(errorText(requestError))
    } finally {
      if (requestId === calculationId.current) setLoading(false)
    }
  }
  useEffect(() => {
    calculate()
    return () => { calculationId.current += 1 }
  }, [distance, baseline, location])
  useEffect(() => {
    if (!location) {
      setTips(null)
      return undefined
    }
    let active = true
    api.post('/sustainability/tips', { lat: location.lat, lon: location.lon, location_name: location.name })
      .then((response) => { if (active) setTips(response.data) })
      .catch((requestError) => { if (active) setError(errorText(requestError)) })
    return () => { active = false }
  }, [location])
  const record = async (item) => {
    if (!location || !data) return
    setError(''); setLogged('')
    try {
      const category = item.chosen_mode.startsWith('carpool') ? 'carpool' : ['bicycle', 'walking'].includes(item.chosen_mode) ? 'active_travel' : ['public_bus', 'metro_rail'].includes(item.chosen_mode) ? 'public_transport' : 'other'
      await api.post('/activities', { category, title: `Travel by ${item.chosen_label}`, distance_km: Number(distance), transport_mode: item.chosen_mode, replaced_mode: baseline, notes: item.methodology_note })
      setLogged('Trip logged to your impact tracker using the estimated factors shown.')
    } catch (requestError) { setError(errorText(requestError)) }
  }
  return <>
    <PageTitle eyebrow="LOWER-EMISSION CHOICES" title="Sustainable living" subtitle={location ? `Compare personal travel choices for ${location.name} with transparent emissions assumptions` : 'Choose a location before viewing local air-quality context.'} />
    {!location ? <LocationPrompt onSelect={setLocation} /> : <section className="card calculator-controls"><label>My usual option<select value={baseline} onChange={(event) => setBaseline(event.target.value)}>{[['petrol_car_solo','Petrol car (solo)'],['diesel_car_solo','Diesel car (solo)'],['motorcycle','Motorcycle / scooter'],['electric_vehicle','Electric vehicle']].map(([value,label]) => <option value={value} key={value}>{label}</option>)}</select></label><label>One-way distance (km)<input type="number" min="0.1" max="2000" step="0.1" required value={distance} onChange={(event) => setDistance(event.target.value)} placeholder="Enter your trip distance" /></label><p className="source">Estimates use documented operational factors; actual vehicle efficiency, occupancy, electricity mix, and trip conditions vary.</p></section>}
    <Notice tone="error">{error}</Notice><Notice tone="success">{logged}</Notice>
    {!location ? null : loading && !data ? <Loading label="Calculating travel alternatives..." /> : data && <>
      <div className="comparison-banner"><div><span className="card-label">YOUR ESTIMATED BASELINE</span><h2>{data.distance_km} km by {data.methodology?.transport_factors?.[baseline]?.label || baseline.replaceAll('_', ' ')}</h2><p>{data.active_travel_advisory}</p></div><div className="comparison-pollution"><span>Available US AQI model estimate</span><strong>{data.current_us_aqi ?? 'Unavailable'}</strong><small>US EPA scale · not a station measurement</small></div></div>
      <div className="section-heading"><div><p className="eyebrow">TRAVEL ALTERNATIVES</p><h2>Compare your options</h2></div><span className="data-badge">Estimated kg CO₂e per trip</span></div>
      <div className="comparison-grid">{(data.transport_comparisons || []).map((item) => <article className="card comparison" key={item.chosen_mode}><div className="comparison-icon"><Leaf size={18} /></div><div className="comparison-title"><h3>{item.chosen_label}</h3><strong>{item.estimated_co2_saved_kg.toFixed(2)} kg saved</strong></div><div className="comparison-bar"><span style={{ width: `${Math.min(100, data.distance_km ? (item.chosen_emissions_kg / Math.max(item.baseline_emissions_kg, 0.001)) * 100 : 0)}%` }} /></div><p>{item.safety_note || 'Check local conditions and route safety before travelling.'}</p><button className="text-action" onClick={() => record(item)}>Log this trip <ArrowRight size={14} /></button></article>)}</div>
      <section className="section-block"><div className="section-heading"><div><p className="eyebrow">AT HOME</p><h2>Easy energy choices</h2></div></div><div className="energy-grid">{(data.energy_alternatives || []).map((item) => <article className="card energy-card" key={item.action_key}><div><h3>{item.label}</h3><p>{item.assumption}</p></div><span>~{item.estimated_co2_saved_kg} kg CO₂e</span></article>)}</div></section>
      <Notice>{data.methodology?.disclaimer || data.aqi_impact_disclaimer}</Notice>
    </>}
    <section className="section-block"><div className="section-heading"><div><p className="eyebrow">PRACTICAL IDEAS</p><h2>Small steps that add up</h2></div>{tips?.source && <span className="data-badge">{tips.ai_available ? <Sparkles size={13} /> : <Leaf size={13} />}{tips.source}</span>}</div>
      {tips?.status_message && <Notice>{tips.status_message}</Notice>}
      {tips?.tips?.length ? <div className="energy-grid">{tips.tips.map((tip, index) => <article className="card sustainable-tip" key={`${tip.title}-${index}`}><h3>{tip.title}</h3><p>{tip.action}</p>{tip.co2_context && <small>{tip.co2_context}</small>}{tip.safety_consideration && <div className="why-box">{tip.safety_consideration}</div>}</article>)}</div> : <div className="empty-state">Sustainable living suggestions are unavailable right now.</div>}
    </section>
  </>
}

function AssistantPage() {
  const [location, setLocation] = useLocation()
  const [messages, setMessages] = useState([])
  const [sessionId, setSessionId] = useState(() => localStorage.getItem('breathewise_chat_session') || '')
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const bottomRef = useRef(null)
  const suggestions = ['Is it safe to go outside today?', 'What is PM2.5?', 'How can I protect my family?', 'How can I improve indoor air?']
  useEffect(() => {
    if (!sessionId) {
      setMessages([{ role: 'assistant', message: `Hello${location?.name ? `! You're viewing ${location.name}` : ''}. I can help explain air-quality data, routines, and practical steps. What would you like to know?` }])
      return
    }
    api.get('/ai/chat/history', { params: { session_id: sessionId } }).then((response) => {
      const history = response.data.messages || []
      setMessages(history.length ? history : [{ role: 'assistant', message: 'Hello! Ask me about air quality, outdoor plans, or ways to improve indoor air.' }])
    }).catch((requestError) => setError(errorText(requestError)))
  }, [sessionId, location])
  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages, loading, bottomRef])
  const send = async (event, question = input) => {
    event?.preventDefault()
    const message = question.trim()
    if (!message || loading || !location) return
    setInput(''); setError('')
    setMessages((current) => [...current, { role: 'user', message }])
    setLoading(true)
    try {
      const response = await api.post('/ai/chat', { message, session_id: sessionId || undefined, location_name: location.name, lat: location.lat, lon: location.lon })
      if (!sessionId) {
        setSessionId(response.data.session_id)
        localStorage.setItem('breathewise_chat_session', response.data.session_id)
      }
      setMessages((current) => [...current, { role: 'assistant', message: response.data.reply }])
    } catch (requestError) {
      setError(errorText(requestError))
      setMessages((current) => [...current, { role: 'assistant', message: 'I could not reach the assistant right now. Your question has not been answered; please check the connection and try again.' }])
    } finally { setLoading(false) }
  }
  const clearChat = async () => {
    if (sessionId) {
      try { await api.delete(`/ai/chat/history/${encodeURIComponent(sessionId)}`) } catch (requestError) { setError(errorText(requestError)); return }
    }
    setMessages([{ role: 'assistant', message: 'Chat cleared. What would you like to explore?' }])
    setSessionId('')
    localStorage.removeItem('breathewise_chat_session')
    setError('')
  }
  return <>
    <PageTitle eyebrow="YOUR ENVIRONMENTAL GUIDE" title="Ask BreatheWise" subtitle={location ? `Answers grounded in available environmental context for ${location.name}` : 'Choose a location for environmental context.'} action={<button className="secondary" onClick={clearChat}><Trash2 size={15} />Clear chat</button>} />
    {!location ? <LocationPrompt onSelect={setLocation} /> : <>
    <div className="assistant-layout"><aside className="card assistant-aside"><div className="assistant-icon"><Bot size={22} /></div><h3>Here to help you breathe smarter</h3><p>Ask about the data, everyday routines, or lower-emission choices. I do not diagnose health conditions.</p><span className="assistant-context"><MapPin size={14} />{location.name}</span><span className="source">Environmental values may be unavailable or model-based. The assistant will say when data is missing.</span></aside>
      <section className="card chat-card"><div className="chat-header"><div><strong>Environmental assistant</strong><span><i /> Context-aware conversation</span></div><MessageCircle size={19} /></div><div className="chat-messages">
        {messages.map((item, index) => <div className={`chat-row ${item.role}`} key={`${index}-${item.role}`}><div className="chat-avatar">{item.role === 'assistant' ? <Leaf size={15} /> : 'You'}</div><div className="message"><span className="message-role">{item.role === 'assistant' ? 'BreatheWise' : 'You'}</span><p>{item.message}</p></div></div>)}
        {loading && <div className="chat-row assistant"><div className="chat-avatar"><Leaf size={15} /></div><div className="message"><span className="message-role">BreatheWise</span><div className="typing-indicator"><i /><i /><i /></div></div></div>}
        <div ref={bottomRef} />
      </div><div className="chat-compose-area">{!loading && messages.length <= 1 && <div className="suggested-questions">{suggestions.map((question) => <button key={question} onClick={(event) => send(event, question)}>{question}</button>)}</div>}<Notice tone="error">{error}</Notice><form className="chat-form" onSubmit={(event) => send(event)}><input value={input} onChange={(event) => setInput(event.target.value)} placeholder="Ask a question..." aria-label="Message to BreatheWise" /><button className="primary" disabled={loading || !input.trim()} aria-label="Send message"><ArrowRight size={18} /></button></form><small>AI responses are informational, not medical advice.</small></div></section>
    </div>
    </>}
  </>
}

function ImpactPage() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [form, setForm] = useState({ category: 'public_transport', title: '', distance_km: '', transport_mode: 'public_bus', replaced_mode: 'petrol_car_solo', energy_action_key: 'led_lighting_day' })
  const load = async () => {
    setLoading(true); setError('')
    try { const response = await api.get('/impact'); setData(response.data) } catch (requestError) { setError(errorText(requestError)) } finally { setLoading(false) }
  }
  useEffect(() => { load() }, [])
  const add = async (event) => {
    event.preventDefault(); setError('')
    try {
      await api.post('/activities', { ...form, distance_km: Number(form.distance_km), title: form.title || `Trip by ${form.transport_mode.replaceAll('_', ' ')}` })
      setForm({ ...form, title: '' })
      await load()
    } catch (requestError) { setError(errorText(requestError)) }
  }
  const remove = async (id) => {
    try { await api.delete(`/activities/${id}`); await load() } catch (requestError) { setError(errorText(requestError)) }
  }
  const activityIcon = (category) => category === 'energy_saving' ? '⚡' : category === 'active_travel' ? '🚲' : category === 'carpool' ? '🚗' : '🚌'
  return <>
    <PageTitle eyebrow="YOUR COLLECTIVE FOOTPRINT" title="Impact tracker" subtitle="Your logged actions and estimated personal CO₂e savings" />
    <Notice tone="error">{error}</Notice>
    {loading && !data ? <Loading label="Loading your impact records..." /> : data && <>
      <div className="impact-stats"><StatCard label="This week" value={data.weekly?.actions_completed ?? 0} detail="completed actions" icon={<Activity size={18} />} /><StatCard label="This week" value={`${Number(data.weekly?.total_co2_saved_kg || 0).toFixed(2)} kg`} detail="estimated CO₂e avoided" icon={<Leaf size={18} />} /><StatCard label="This month" value={data.monthly?.public_transport_trips ?? 0} detail="public transport trips" icon={<Wind size={18} />} /><StatCard label="All-time" value={data.all_time?.actions_completed ?? 0} detail="actions in your history" icon={<Heart size={18} />} /></div>
      <div className="impact-main-grid"><section className="card chart-card"><div className="card-head"><div><span className="card-label">YOUR DAILY PROGRESS</span><p>Recorded CO₂e savings · last 14 days</p></div><span className="chart-period">Personal estimate</span></div>{data.daily_trend?.length ? <div className="chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={data.daily_trend}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="label" /><YAxis /><Tooltip /><Bar dataKey="co2_saved_kg" name="CO₂e saved (kg)" fill="#4e9d78" radius={[5, 5, 0, 0]} /></BarChart></ResponsiveContainer></div> : <div className="empty-state">No recorded impact history in this period yet. Log an activity to start your chart.</div>}</section>
        <section className="card badges-card"><div className="card-head"><div><span className="card-label">MILESTONES</span><p>Earned through completed actions</p></div><Sparkles size={18} /></div>{data.badges?.length ? data.badges.map((badge) => <div className="badge-row" key={badge.id}><span className="badge-icon"><Leaf size={17} /></span><div><strong>{badge.name}</strong><p>{badge.description}</p></div></div>) : <div className="empty-state">Your first action starts the journey. Log a sustainable choice to earn a milestone.</div>}</section></div>
      <div className="impact-main-grid"><section className="card log-card"><div className="section-heading"><div><p className="eyebrow">MAKE IT COUNT</p><h2>Log an activity</h2></div></div><form className="activity-form" onSubmit={add}><label>Activity type<select value={form.category} onChange={(event) => setForm({ ...form, category: event.target.value, transport_mode: event.target.value === 'carpool' ? 'carpool_2' : event.target.value === 'active_travel' ? 'bicycle' : 'public_bus' })}><option value="public_transport">Public transportation</option><option value="carpool">Carpool</option><option value="active_travel">Walking or cycling</option><option value="energy_saving">Energy saving</option><option value="indoor_air">Indoor air action</option></select></label>{['public_transport', 'carpool', 'active_travel'].includes(form.category) && <><label>Travel mode<select value={form.transport_mode} onChange={(event) => setForm({ ...form, transport_mode: event.target.value })}>{[['public_bus','Public bus'],['metro_rail','Metro / rail'],['carpool_2','Carpool (2 occupants)'],['carpool_3','Carpool (3+ occupants)'],['bicycle','Bicycle'],['walking','Walking'],['electric_vehicle','Electric vehicle']].map(([value,label]) => <option value={value} key={value}>{label}</option>)}</select></label><label>Replaced mode<select value={form.replaced_mode} onChange={(event) => setForm({ ...form, replaced_mode: event.target.value })}>{[['petrol_car_solo','Petrol car (solo)'],['diesel_car_solo','Diesel car (solo)'],['motorcycle','Motorcycle / scooter']].map(([value,label]) => <option value={value} key={value}>{label}</option>)}</select></label><label>Distance (km)<input type="number" min="0.1" max="2000" step="0.1" required value={form.distance_km} onChange={(event) => setForm({ ...form, distance_km: event.target.value })} /></label></>}{form.category === 'energy_saving' && <label>Documented energy action<select value={form.energy_action_key} onChange={(event) => setForm({ ...form, energy_action_key: event.target.value })}><option value="led_lighting_day">LED / unused lights (~1.5 kWh)</option><option value="ac_thermostat_shift">Adjust AC setpoint or runtime (~2.5 kWh)</option><option value="cold_wash_laundry">Cold wash and air dry (~2.8 kWh)</option><option value="unplug_standby">Reduce appliance standby (~0.8 kWh)</option></select></label>}<label>Activity name<input value={form.title} onChange={(event) => setForm({ ...form, title: event.target.value })} placeholder="e.g. Shared the commute" /></label><button className="primary" type="submit">Save activity</button></form><p className="source">CO₂e savings are estimated from published factors and your supplied distance/mode, not measured emissions. Energy estimates use the selected action's documented assumptions.</p></section>
        <section className="card history-card"><div className="section-heading"><div><p className="eyebrow">YOUR RECORD</p><h2>Recent activities</h2></div></div>{data.recent_activities?.length ? data.recent_activities.map((activity) => <div className="history-row" key={activity.id}><span className="history-icon">{activityIcon(activity.category)}</span><div className="history-detail"><strong>{activity.title}</strong><span>{activity.activity_date} · {activity.distance_km ? `${activity.distance_km} km` : activity.category.replaceAll('_', ' ')}</span></div><div className="history-saved">{Number(activity.estimated_co2_saved_kg).toFixed(2)} kg<small>CO₂e</small></div><button className="icon-btn danger-icon" title="Delete activity" onClick={() => remove(activity.id)}><Trash2 size={15} /></button></div>) : <div className="empty-state">No activities yet. Record your first sustainable choice.</div>}</section></div>
      <section className="section-block"><div className="section-heading"><div><p className="eyebrow">A LITTLE GOES A LONG WAY</p><h2>Family challenges</h2></div></div><div className="challenge-grid">{(data.challenges || []).map((challenge) => { const progress = Math.min(100, challenge.target ? Number(challenge.current) / Number(challenge.target) * 100 : 0); return <article className="card challenge-card" key={challenge.id}><div className="challenge-head"><h3>{challenge.title}</h3><span>{challenge.current} / {challenge.target} {challenge.unit}</span></div><p>{challenge.description}</p><div className="progress-track"><span style={{ width: `${progress}%` }} /></div></article> })}</div></section>
    </>}
  </>
}

function StatCard({ label, value, detail, icon }) {
  return <section className="card stat-card"><div className="stat-icon">{icon}</div><div><span>{label}</span><strong>{value}</strong><small>{detail}</small></div></section>
}

function FamilyPage() {
  const [members, setMembers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [editing, setEditing] = useState(null)
  const [saving, setSaving] = useState(false)
  const emptyMember = { name: '', age_group: 'adult', activity_level: 'moderate', sensitivity_category: 'none', notes: '' }
  const [form, setForm] = useState(emptyMember)
  const load = async () => {
    setLoading(true)
    try { const response = await api.get('/family'); setMembers(response.data.family_members || []); setError('') } catch (requestError) { setError(errorText(requestError)) } finally { setLoading(false) }
  }
  useEffect(() => { load() }, [])
  const startEdit = (member) => { setEditing(member.id); setForm({ name: member.name, age_group: member.age_group, activity_level: member.activity_level, sensitivity_category: member.sensitivity_category, notes: member.notes || '' }) }
  const reset = () => { setEditing(null); setForm(emptyMember) }
  const save = async (event) => {
    event.preventDefault(); setSaving(true); setError('')
    try {
      if (editing) await api.put(`/family/${editing}`, form)
      else await api.post('/family', form)
      reset(); await load()
    } catch (requestError) { setError(errorText(requestError)) } finally { setSaving(false) }
  }
  const remove = async (id) => {
    if (!window.confirm('Remove this family profile?')) return
    try { await api.delete(`/family/${id}`); await load() } catch (requestError) { setError(errorText(requestError)) }
  }
  return <>
    <PageTitle eyebrow="HOUSEHOLD" title="Family profiles" subtitle="Set non-medical preferences to tailor air-quality guidance for your household" />
    <Notice tone="error">{error}</Notice>
    <div className="family-layout"><section className="card family-form-card"><div className="section-heading"><div><p className="eyebrow">{editing ? 'UPDATE PROFILE' : 'ADD TO YOUR HOUSEHOLD'}</p><h2>{editing ? 'Edit family member' : 'New family member'}</h2></div>{editing && <button className="icon-btn" onClick={reset} aria-label="Cancel edit"><X size={18} /></button>}</div><form className="family-form" onSubmit={save}><label>Name<input required minLength="2" maxLength="100" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="First name or nickname" /></label><label>Age group<select value={form.age_group} onChange={(event) => setForm({ ...form, age_group: event.target.value })}><option value="infant_toddler">Infant / toddler</option><option value="child">Child</option><option value="teen">Teen</option><option value="adult">Adult</option><option value="older_adult">Older adult</option></select></label><label>Typical activity level<select value={form.activity_level} onChange={(event) => setForm({ ...form, activity_level: event.target.value })}><option value="low">Mostly indoors / low</option><option value="moderate">Moderate</option><option value="high">High activity</option><option value="outdoor_worker">Works outdoors</option></select></label><label>General preference<select value={form.sensitivity_category} onChange={(event) => setForm({ ...form, sensitivity_category: event.target.value })}><option value="none">No specific preference</option><option value="general_air_sensitivity">Extra air-quality caution</option><option value="outdoor_exercise_caution">Caution with outdoor exercise</option><option value="heat_cold_caution">Caution in heat or cold</option></select></label><label>Optional note<input maxLength="255" value={form.notes} onChange={(event) => setForm({ ...form, notes: event.target.value })} placeholder="Anything useful for routine planning" /></label><p className="source">Please do not add diagnoses or sensitive medical information.</p><button className="primary" disabled={saving}>{saving ? 'Saving...' : editing ? 'Save changes' : 'Add family member'}</button></form></section>
      <section className="family-list"><div className="section-heading"><div><p className="eyebrow">YOUR HOUSEHOLD</p><h2>{members.length} {members.length === 1 ? 'profile' : 'profiles'}</h2></div></div>{loading ? <Loading /> : members.length ? members.map((member) => <article className="card family-member-card" key={member.id}><div className="avatar">{member.name.charAt(0).toUpperCase()}</div><div className="family-member-info"><h3>{member.name}</h3><p>{member.age_group.replaceAll('_', ' ')} · {member.activity_level.replaceAll('_', ' ')}</p><span>{member.sensitivity_category === 'none' ? 'No added sensitivity preference' : member.sensitivity_category.replaceAll('_', ' ')}</span>{member.notes && <small>{member.notes}</small>}</div><div className="family-actions"><button className="secondary small-button" onClick={() => startEdit(member)}>Edit</button><button className="icon-btn danger-icon" title={`Remove ${member.name}`} onClick={() => remove(member.id)}><Trash2 size={16} /></button></div></article>) : <div className="card empty-card"><Users size={24} /><h3>No profiles yet</h3><p>Add household profiles to personalize routines and air-quality reminders.</p></div>}</section></div>
  </>
}

function MapClick({ onPick }) {
  useMapEvents({ click(event) { onPick(event.latlng.lat, event.latlng.lng) } })
  return null
}

function LocationsPage() {
  const [location, setLocation] = useLocation()
  const [saved, setSaved] = useState([])
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [overview, setOverview] = useState(null)
  const loadSaved = async () => {
    try { const response = await api.get('/locations/saved'); setSaved(response.data.saved_locations || []) } catch (requestError) { setError(errorText(requestError)) }
  }
  useEffect(() => { loadSaved() }, [])
  useEffect(() => {
    if (!location) {
      setOverview(null)
      return undefined
    }
    setOverview(null)
    let active = true
    api.get('/environment/overview', { params: { lat: location.lat, lon: location.lon } }).then((response) => { if (active) setOverview(response.data) }).catch((requestError) => { if (active) setError(errorText(requestError)) })
    return () => { active = false }
  }, [location])
  const pickCoordinates = async (lat, lon) => {
    try {
      const response = await api.get('/locations/reverse', { params: { lat, lon } })
      const item = response.data
      setLocation({ name: item.display_name || item.name, city: item.name, region: item.region, country: item.country, lat, lon })
    } catch (requestError) { setError(errorText(requestError)) }
  }
  const saveCurrent = async () => {
    if (!location) return
    setError(''); setMessage('')
    try {
      await api.post('/locations/saved', { label: location.city || location.name, city: location.city || location.name, region: location.region, country: location.country, latitude: location.lat, longitude: location.lon, is_default: true })
      setMessage(`${location.name} saved to your account.`)
      await loadSaved()
    } catch (requestError) { setError(errorText(requestError)) }
  }
  const remove = async (id) => {
    try { await api.delete(`/locations/saved/${id}`); await loadSaved() } catch (requestError) { setError(errorText(requestError)) }
  }
  return <>
    <PageTitle eyebrow="LOCATION INTELLIGENCE" title="Explore a location" subtitle="Search any city, explore the map, and view available environmental context." action={<LocationPicker value={location} onSelect={setLocation} compact />} />
    <Notice tone="error">{error}</Notice><Notice tone="success">{message}</Notice>
    {!location ? <LocationPrompt onSelect={setLocation} /> :
    <div className="location-layout"><section className="card map-card"><div className="map-title"><div><span className="card-label">SELECTED AREA</span><h2>{location.name}</h2><small>{Number(location.lat).toFixed(5)}, {Number(location.lon).toFixed(5)}</small></div><button className="secondary" onClick={saveCurrent}><Plus size={15} />Save location</button></div><MapContainer center={[Number(location.lat), Number(location.lon)]} zoom={11} scrollWheelZoom={false} key={`${location.lat}-${location.lon}`}><TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" /><CircleMarker center={[Number(location.lat), Number(location.lon)]} radius={9} pathOptions={{ color: '#34785b', fillColor: '#62a17d', fillOpacity: 0.8 }} /><MapClick onPick={pickCoordinates} /></MapContainer><p className="source">Click on the map to select a nearby point. Forecasts are not direct monitoring station observations.</p></section>
      <div className="location-sidebar"><section className="card location-data-card"><span className="card-label">AIR QUALITY · US AQI</span><div className="location-aqi"><strong>{overview?.air_quality?.current?.us_aqi ?? '—'}</strong><span>{aqiInfo(overview?.air_quality?.current?.us_aqi).label}</span></div><p>{overview?.air_quality?.source_disclaimer || overview?.air_quality?.error || 'Atmospheric forecast availability will be shown here.'}</p></section><section className="card saved-list"><div className="section-heading"><div><span className="card-label">SAVED PLACES</span><p>Only visible to your account</p></div></div>{saved.length ? saved.map((item) => <div className="saved-place" key={item.id}><button className="saved-place-select" onClick={() => setLocation({ name: [item.city, item.region, item.country].filter(Boolean).join(', '), city: item.city, region: item.region, country: item.country, lat: Number(item.latitude), lon: Number(item.longitude) })}><MapPin size={15} /><span><strong>{item.label}</strong><small>{item.city}, {item.region}</small></span></button><button className="icon-btn danger-icon" title="Remove saved location" onClick={() => remove(item.id)}><Trash2 size={14} /></button></div>) : <div className="empty-state">Save places to return to them quickly.</div>}</section></div></div>
    }
  </>
}

function SettingsPage() {
  const [profile, setProfile] = useState(null)
  const [preferences, setPreferences] = useState({})
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  useEffect(() => {
    api.get('/profile').then((response) => { setProfile(response.data.user); setPreferences(response.data.preferences || {}) }).catch((requestError) => setError(errorText(requestError))).finally(() => setLoading(false))
  }, [])
  const save = async (event) => {
    event.preventDefault(); setSaving(true); setError(''); setMessage('')
    try {
      const response = await api.put('/profile', { ...profile, preferences })
      setProfile(response.data.user)
      setPreferences(response.data.preferences || preferences)
      localStorage.setItem('breathewise_user', JSON.stringify(response.data.user))
      setMessage('Your profile and preferences have been saved.')
    } catch (requestError) { setError(errorText(requestError)) } finally { setSaving(false) }
  }
  if (loading) return <Loading label="Loading your profile..." />
  return <>
    <PageTitle eyebrow="YOUR ACCOUNT" title="Settings" subtitle="Manage your profile, air-quality preferences, and routine context." />
    <Notice tone="error">{error}</Notice><Notice tone="success">{message}</Notice>
    <form className="card settings-card" onSubmit={save}><div className="section-heading"><div><p className="eyebrow">PROFILE</p><h2>About you</h2></div><ShieldCheck size={20} /></div><div className="settings-grid"><label>Full name<input required minLength="2" value={profile?.name || ''} onChange={(event) => setProfile({ ...profile, name: event.target.value })} /></label><label>Email address<input disabled value={profile?.email || ''} /><small>Email address cannot be changed here.</small></label><label>Home city<input value={profile?.city || ''} onChange={(event) => setProfile({ ...profile, city: event.target.value })} /></label><label>Preferred transportation<select value={profile?.preferred_transport || 'public_transit'} onChange={(event) => setProfile({ ...profile, preferred_transport: event.target.value })}>{[['public_transit','Public transit'],['carpool','Carpool'],['walking','Walking'],['cycling','Cycling'],['two_wheeler','Two-wheeler'],['personal_car_petrol','Petrol car'],['personal_car_diesel','Diesel car'],['electric_vehicle','Electric vehicle'],['work_from_home','Work from home']].map(([value,label]) => <option value={value} key={value}>{label}</option>)}</select></label><label>Occupation or daily activity<input value={profile?.occupation || ''} onChange={(event) => setProfile({ ...profile, occupation: event.target.value })} /></label></div><div className="section-heading settings-subheading"><div><p className="eyebrow">YOUR PREFERENCES</p><h2>Daily guidance</h2></div></div><div className="settings-grid"><label>AQI display standard<select value={preferences.aqi_standard || 'us_aqi'} onChange={(event) => setPreferences({ ...preferences, aqi_standard: event.target.value })}><option value="us_aqi">US AQI (EPA scale)</option><option value="european_aqi">European AQI</option></select></label><label>Weekly work schedule<input value={preferences.work_schedule || ''} onChange={(event) => setPreferences({ ...preferences, work_schedule: event.target.value })} placeholder="e.g. 09:00 - 18:00" /></label><label>School schedule<input value={preferences.school_schedule || ''} onChange={(event) => setPreferences({ ...preferences, school_schedule: event.target.value })} placeholder="e.g. 08:30 - 15:30" /></label><label>Alert threshold (US AQI)<input type="number" min="25" max="400" value={preferences.alert_threshold_aqi ?? 101} onChange={(event) => setPreferences({ ...preferences, alert_threshold_aqi: Number(event.target.value) })} /></label></div><label className="toggle-row settings-toggle"><input type="checkbox" checked={Boolean(preferences.indoor_purifier_available)} onChange={(event) => setPreferences({ ...preferences, indoor_purifier_available: event.target.checked })} /><span>Air purifier available at home</span></label><button className="primary" disabled={saving}>{saving ? 'Saving...' : 'Save settings'}</button></form>
  </>
}

function ProtectedApp() {
  return localStorage.getItem('breathewise_token') ? <AppShell /> : <Navigate to="/login" replace />
}

export default function BreatheWiseApp() {
  return <BrowserRouter><Routes><Route path="/login" element={<AuthPage />} /><Route path="/register" element={<AuthPage initialRegister />} /><Route path="/*" element={<ProtectedApp />} /></Routes></BrowserRouter>
}
