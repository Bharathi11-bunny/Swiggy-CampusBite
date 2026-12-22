import React, { useEffect, useMemo, useState } from 'react'

const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'
const money = n => `₹${Number(n || 0).toFixed(0)}`
const request = async (path, options = {}) => {
  const response = await fetch(`${API}${path}`, { headers: { 'Content-Type': 'application/json', ...(localStorage.getItem('campusbite_token') ? { Authorization: `Bearer ${localStorage.getItem('campusbite_token')}` } : {}), ...(options.headers || {}) }, ...options })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.detail || data.message || `Request failed (${response.status})`)
  return data
}

function App() {
  const [authUser, setAuthUser] = useState(() => JSON.parse(localStorage.getItem('campusbite_user') || 'null'))
  const USER = authUser?.id || ''
  const [tab, setTab] = useState('discover')
  const [restaurants, setRestaurants] = useState([])
  const [blocks, setBlocks] = useState([])
  const [alerts, setAlerts] = useState([])
  const [orders, setOrders] = useState([])
  const [profile, setProfile] = useState(null)
  const [search, setSearch] = useState('')
  const [selected, setSelected] = useState(null)
  const [menu, setMenu] = useState([])
  const [cart, setCart] = useState([])
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [groups, setGroups] = useState([])
  const [groupId, setGroupId] = useState('')
  const [group, setGroup] = useState(null)
  const [groupName, setGroupName] = useState('Movie night feast')
  const [joinName, setJoinName] = useState('Bharathi')
  const [aiPrompt, setAiPrompt] = useState('Suggest something tasty under ₹150')
  const [aiMessages, setAiMessages] = useState([{ role: 'assistant', text: 'Hi! I am Campus Chef. Tell me your budget, cravings or dietary preference.' }])
  const [recommendations, setRecommendations] = useState([])

  const loadBase = async () => {
    setBusy(true); setError('')
    try {
      const [r, b, a, o, p] = await Promise.all([
        request('/api/restaurants'), request('/api/hostel-blocks'), request(`/api/alerts?user_id=${USER}`), request(`/api/orders?user_id=${USER}`), request(`/api/profile/${USER}`)
      ])
      setRestaurants(r); setBlocks(b); setAlerts(a); setOrders(o); setProfile(p)
    } catch (e) { setError(`${e.message}. Check that the backend is running at ${API}.`) }
    finally { setBusy(false) }
  }
  useEffect(() => { if (authUser) loadBase() }, [authUser])
  useEffect(() => { if (notice) { const t = setTimeout(() => setNotice(''), 3500); return () => clearTimeout(t) } }, [notice])

  const filtered = useMemo(() => restaurants.filter(r => `${r.name} ${r.cuisine} ${r.tagline}`.toLowerCase().includes(search.toLowerCase())), [restaurants, search])
  const cartTotal = cart.reduce((sum, item) => sum + item.price * item.quantity, 0)
  const addToCart = item => setCart(current => {
    const found = current.find(x => x.id === item.id)
    return found ? current.map(x => x.id === item.id ? { ...x, quantity: x.quantity + 1 } : x) : [...current, { id: item.id, name: item.name, price: item.price, is_veg: item.is_veg, quantity: 1 }]
  })
  const changeQty = (id, delta) => setCart(c => c.map(x => x.id === id ? { ...x, quantity: x.quantity + delta } : x).filter(x => x.quantity > 0))

  const openRestaurant = async r => {
    setSelected(r); setError('')
    try { const detail = await request(`/api/restaurants/${r.id}`); setMenu(detail.menu || []); setTab('restaurant') }
    catch (e) { setError(e.message) }
  }
  const checkout = async () => {
    if (!selected || !cart.length) return
    try {
      const result = await request('/api/orders', { method: 'POST', body: JSON.stringify({ user_id: USER, restaurant_name: selected.name, hostel_block: profile?.hostel_block || '', items: cart.map(x => ({ menu_item_id: x.id, item_name: x.name, unit_price: x.price, quantity: x.quantity, is_veg: x.is_veg })) }) })
      setNotice(`Order ${result.id} saved! This is a prototype order; no real order or payment was placed.`); setCart([]); await loadBase(); setTab('orders')
    } catch (e) { setError(e.message) }
  }
  const createGroup = async () => {
    try { const g = await request('/api/groups', { method: 'POST', body: JSON.stringify({ title: groupName, host_name: profile?.name || 'Bharathi', host_user_id: USER }) }); setGroup(g); setGroupId(g.id); setNotice(`Group created. Invite code: ${g.code}`) }
    catch (e) { setError(e.message) }
  }
  const refreshGroup = async id => { try { const g = await request(`/api/groups/${id}`); setGroup(g); setGroupId(id) } catch (e) { setError(e.message) } }
  const joinGroup = async () => {
    if (!groupId.trim()) return
    try { const g = await request(`/api/groups/${groupId}/join`, { method: 'POST', body: JSON.stringify({ name: joinName }) }); setGroup(g); setNotice('You joined the group!') }
    catch (e) { setError(e.message) }
  }
  const addGroupFood = async item => {
    if (!group?.members?.length) return setError('Create or join a group first.')
    const member = group.members.find(m => m.name === (profile?.name || 'Bharathi')) || group.members[0]
    try { const g = await request(`/api/groups/${group.id}/items`, { method: 'POST', body: JSON.stringify({ member_id: member.id, menu_item_id: item.id, restaurant_id: item.restaurant_id, restaurant_name: item.restaurant_name || selected?.name || '', item_name: item.name, unit_price: item.price, quantity: 1, is_veg: item.is_veg }) }); setGroup(g); setNotice(`${item.name} added to group cart`) }
    catch (e) { setError(e.message) }
  }
  const createAlert = async restaurantId => {
    try { await request('/api/alerts', { method: 'POST', body: JSON.stringify({ user_id: USER, restaurant_id: restaurantId, hostel_block_id: null, notify_type: 'back_open' }) }); setAlerts(await request(`/api/alerts?user_id=${USER}`)); setNotice('Availability alert saved in this app.') }
    catch (e) { setError(e.message) }
  }
  const askChef = async () => {
    if (!aiPrompt.trim()) return
    const prompt = aiPrompt; setAiMessages(m => [...m, { role: 'user', text: prompt }]); setAiPrompt('')
    try { const result = await request('/api/ai/chat', { method: 'POST', body: JSON.stringify({ user_id: USER, session_id: 'web', message: prompt, context: { budget: profile?.default_budget || 200, dietary_pref: profile?.dietary_pref || 'all', hostel_block: profile?.hostel_block || '' } }) }); setAiMessages(m => [...m, { role: 'assistant', text: result.content || result.reply || result.response || 'Here are a few ideas from your campus menu.' }]) }
    catch (e) { setAiMessages(m => [...m, { role: 'assistant', text: `I could not reach the AI service: ${e.message}` }]) }
  }
  const getRecommendations = async () => {
    try { const r = await request('/api/ai/recommendations', { method: 'POST', body: JSON.stringify({ user_id: USER, budget: profile?.default_budget || 200, dietary_pref: profile?.dietary_pref || 'all', meal_type: 'any', limit: 6 }) }); setRecommendations(r.recommendations || []) }
    catch (e) { setError(e.message) }
  }
  const saveProfile = async () => {
    try { const p = await request(`/api/profile/${USER}`, { method: 'PATCH', body: JSON.stringify(profile) }); setProfile(p); setNotice('Your preferences were saved.') }
    catch (e) { setError(e.message) }
  }

  if (!authUser) return <AuthScreen onAuthenticated={user => { localStorage.setItem('campusbite_user', JSON.stringify(user)); setAuthUser(user) }} />

  const nav = [ ['discover','⌂','Discover'], ['group','♧','GroupFeast'], ['hostel','◷','Hostel Hours'], ['chef','✦','Food AI'], ['orders','▤','Orders'], ['profile','○','Profile'] ]
  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark">S</div><div><b>swiggy<span> 3.0</span></b><small>CAMPUS EDITION</small></div></div>
      <div className="campus-chip"><span className="live-dot"/> CAMPUS MODE <b>●</b></div>
      <div className="nav-label">WORKSPACE</div>
      <nav>{nav.map(([id, icon, label]) => <button key={id} className={`nav-item ${tab === id || (id === 'discover' && tab === 'restaurant') ? 'active' : ''}`} onClick={() => setTab(id)}><span className="nav-icon">{icon}</span>{label}{id === 'orders' && orders.length > 0 && <i>{orders.length}</i>}</button>)}</nav>
      <div className="sidebar-bottom"><div className="student-avatar">{(profile?.name || 'B').slice(0,1).toUpperCase()}</div><div><b>{profile?.name || 'Student'}</b><small>{profile?.hostel_block || 'Campus resident'}</small></div><button className="more-btn" title="Log out" onClick={async () => { try { await request('/api/auth/logout', { method: 'POST' }) } catch {} localStorage.removeItem('campusbite_token'); localStorage.removeItem('campusbite_user'); setAuthUser(null); }}>↪</button></div>
    </aside>
    <main className="main-area">
      <header className="topbar"><div className="breadcrumb">Workspace <span>/</span> <b>{nav.find(x => x[0] === tab)?.[2] || 'Restaurant'}</b></div><div className="top-actions"><span className="location-pill">⌖ <span>{profile?.campus_name || 'Your Campus'}</span></span><button className="icon-button" onClick={loadBase} title="Refresh">↻</button><div className="top-avatar">{(profile?.name || 'B').slice(0,1).toUpperCase()}</div></div></header>
      <div className="content">
        {notice && <div className="toast success">✓ {notice}<button onClick={() => setNotice('')}>×</button></div>}
        {error && <div className="toast error">! {error}<button onClick={() => setError('')}>×</button></div>}
        {tab === 'discover' && <>
          <section className="hero"><div className="hero-copy"><div className="eyebrow"><span/> MADE FOR CAMPUS LIFE</div><h1>Good food.<br/><em>Great campus</em> vibes.</h1><p>Your campus cravings, sorted. Discover student deals, late-night bites and group orders.</p><div className="hero-actions"><button className="primary-btn" onClick={() => document.getElementById('restaurant-list')?.scrollIntoView({ behavior: 'smooth' })}>Explore food <span>↗</span></button><button className="text-btn" onClick={() => setTab('group')}>Plan a group feast →</button></div></div><div className="hero-art"><div className="art-circle circle-one"/><div className="art-circle circle-two"/><div className="food-emoji">🍜</div><div className="floating-card float-top"><span>⭐</span><div><b>4.8 rating</b><small>Campus favourites</small></div></div><div className="floating-card float-bottom"><span>⚡</span><div><b>Fast delivery</b><small>To your hostel gate</small></div></div></div><div className="hero-index">01 <span>—</span> 04</div></section>
          <div className="stats-row"><div><b>{restaurants.length || '—'}</b><span>Campus restaurants</span></div><div><b>24/7</b><span>Craving support</span></div><div><b>4</b><span>Smart modules</span></div><div><b>₹</b><span>Student-first deals</span></div></div>
          <section className="section" id="restaurant-list"><div className="section-heading"><div><div className="eyebrow muted">THE CAMPUS MENU</div><h2>Find your next <em>favourite.</em></h2><p>Handpicked places around your campus.</p></div><div className="search-box"><span>⌕</span><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search restaurants or cuisine"/><kbd>⌘ K</kbd></div></div>
            <div className="filter-row"><span className="filter-active">All restaurants</span><span>Top rated</span><span>Student deals</span><span>Late night</span><span className="results-count">{filtered.length} PLACES</span></div>
            {busy && !restaurants.length ? <div className="empty-state">Loading campus restaurants…</div> : <div className="restaurant-grid">{filtered.map((r, i) => <article className="restaurant-card" key={r.id}><button className="restaurant-image" onClick={() => openRestaurant(r)} style={{ backgroundImage: `linear-gradient(0deg,rgba(0,0,0,.22),transparent),url(${r.image_url})` }}><span className="image-badge">{r.offer_badge || 'CAMPUS PICK'}</span><span className="image-arrow">↗</span></button><div className="restaurant-info"><div className="restaurant-title"><h3>{r.name}</h3><span className="rating">★ {r.rating}</span></div><p>{r.cuisine}</p><div className="restaurant-meta"><span>◷ {r.delivery_mins} min</span><span>·</span><span>{r.distance_km} km</span><span>·</span><span>{money(r.avg_price_for_one)} for one</span></div><div className="card-footer"><span className={r.is_open_now ? 'open-status' : 'closed-status'}>● {r.is_open_now ? 'Open now' : 'Closed'}</span><button onClick={() => openRestaurant(r)}>View menu <b>→</b></button></div></div></article>)}</div>}
          </section>
          <section className="module-strip"><div><div className="eyebrow muted">MORE THAN FOOD DELIVERY</div><h2>Campus life, <em>made easier.</em></h2></div><button onClick={() => setTab('group')}>Explore all modules ↗</button><div className="module-mini"><span>♧</span><b>GroupFeast</b><small>One cart. Everyone's cravings.</small></div><div className="module-mini"><span>◷</span><b>Hostel Hours</b><small>Know what's open, when.</small></div><div className="module-mini"><span>✦</span><b>Food Intelligence</b><small>Your personal food assistant.</small></div></section>
        </>}
        {tab === 'restaurant' && selected && <><button className="back-link" onClick={() => setTab('discover')}>← Back to restaurants</button><div className="restaurant-banner" style={{ backgroundImage: `linear-gradient(90deg,rgba(25,22,19,.88),rgba(25,22,19,.12)),url(${selected.image_url})` }}><div><span className="eyebrow">CAMPUS RESTAURANT</span><h1>{selected.name}</h1><p>{selected.cuisine} · ★ {selected.rating} · {selected.delivery_mins} min</p></div></div><div className="menu-layout"><section className="section menu-section"><div className="section-heading"><div><div className="eyebrow muted">FRESHLY PREPARED</div><h2>Explore the <em>menu.</em></h2></div></div><div className="menu-list">{menu.map(item => <div className="menu-item" key={item.id}><div className="veg-mark" data-veg={item.is_veg}>●</div><div className="menu-text"><b>{item.name}</b><strong>{money(item.price)} {item.original_price && <del>{money(item.original_price)}</del>}</strong><p>{item.description}</p><small>★ {item.rating} · {item.prep_mins} min {item.is_student_deal ? '· Student deal' : ''}</small></div><div className="menu-thumb" style={{ backgroundImage: `url(${item.image_url})` }}><button onClick={() => addToCart(item)}>ADD +</button>{group && <button className="group-add" onClick={() => addGroupFood(item)}>GROUP +</button>}</div></div>)}</div></section><aside className="cart-panel"><div className="panel-heading"><h3>Your cart</h3><span>{cart.reduce((n,x) => n+x.quantity,0)} ITEMS</span></div>{cart.length ? <><div className="cart-lines">{cart.map(x => <div className="cart-line" key={x.id}><div><b>{x.name}</b><small>{money(x.price)} each</small></div><div className="qty"><button onClick={() => changeQty(x.id,-1)}>−</button>{x.quantity}<button onClick={() => changeQty(x.id,1)}>+</button></div></div>)}</div><div className="cart-total"><span>Subtotal</span><b>{money(cartTotal)}</b></div><button className="primary-btn full" onClick={checkout}>Place prototype order · {money(cartTotal+25)}</button><small className="fine-print">Delivery fee may apply. Checkout is simulated; no payment is collected.</small></> : <div className="cart-empty"><span>🛍️</span><b>Your cart is waiting</b><small>Add something delicious from the menu.</small></div>}</aside></div></>}
        {tab === 'group' && <><PageIntro eyebrow="EAT TOGETHER, PAY YOUR WAY" title={<>Big cravings. <em>One group cart.</em></>} desc="Start a shared feast, invite your friends and split the bill your way."/><div className="two-col"><section className="surface-card"><div className="card-kicker">01 / START A FEAST</div><h3>Create your group</h3><p>Give your group a name and create a shared cart.</p><label>Group name</label><input className="field" value={groupName} onChange={e => setGroupName(e.target.value)}/><button className="primary-btn" onClick={createGroup}>Create group ↗</button>{group && <div className="invite-box"><small>YOUR INVITE CODE</small><b>{group.code}</b><span>Group ID: {group.id}</span><button className="outline-btn" onClick={() => navigator.clipboard?.writeText(group.id)}>Copy group ID</button></div>}</section><section className="surface-card"><div className="card-kicker">02 / JOIN YOUR FRIENDS</div><h3>Got an invite?</h3><p>Enter the group ID shared by your friend.</p><label>Your name</label><input className="field" value={joinName} onChange={e => setJoinName(e.target.value)}/><label>Group ID</label><input className="field" value={groupId} onChange={e => setGroupId(e.target.value)} placeholder="grp_…"/><button className="dark-btn" onClick={joinGroup}>Join group →</button><button className="subtle-btn" onClick={() => refreshGroup(groupId)}>Load existing group</button></section></div>{group && <section className="surface-card group-detail"><div className="section-heading"><div><div className="eyebrow muted">LIVE SHARED CART</div><h2>{group.title}</h2><p>Invite code: <b>{group.code}</b> · {group.members?.length || 0} members</p></div><span className="status-pill">● {group.status}</span></div><div className="group-members">{(group.members || []).map(m => <span key={m.id} className="member-chip">{m.name} {m.is_host ? '· Host' : ''}</span>)}</div><div className="cart-lines">{(group.items || group.cart_items || []).map(item => <div className="cart-line" key={item.id}><div><b>{item.item_name}</b><small>Added by {item.member_name || 'member'} · Qty {item.quantity}</small></div><b>{money(item.unit_price * item.quantity)}</b></div>)}</div><div className="cart-total"><span>Group subtotal</span><b>{money(group.subtotal)}</b></div><p className="fine-print">Group payment is a simulation only. No money is collected.</p></section>}<section className="surface-card"><div className="section-heading"><div><div className="eyebrow muted">ADD TO THE FEAST</div><h2>Popular <em>campus bites.</em></h2></div></div><div className="quick-foods">{restaurants.slice(0,4).map(r => <button key={r.id} onClick={() => openRestaurant(r)}><span>🍽️</span><b>{r.name}</b><small>{r.cuisine}</small></button>)}</div><p className="fine-print">Open a restaurant menu to browse dishes. Create or join a group before adding group items.</p></section></>}
        {tab === 'hostel' && <><PageIntro eyebrow="YOUR HOSTEL, YOUR HOURS" title={<>Late-night plans? <em>We've got you.</em></>} desc="Keep track of campus food availability and save alerts for the places you love."/><div className="hostel-highlight"><div><span>◷</span><div><b>Hostel Hours</b><small>Availability updates for your campus</small></div></div><div className="hostel-number"><b>{blocks.length}</b><small>HOSTEL BLOCKS</small></div></div><section className="section"><div className="section-heading"><div><div className="eyebrow muted">CAMPUS DIRECTORY</div><h2>Who's <em>serving?</em></h2></div></div><div className="restaurant-grid">{restaurants.map(r => <article className="availability-card" key={r.id}><div className="availability-top"><span className={r.is_open_now ? 'open-status' : 'closed-status'}>● {r.is_open_now ? 'Open now' : 'Currently closed'}</span><span>{r.open_until ? `Until ${r.open_until}` : ''}</span></div><h3>{r.name}</h3><p>{r.cuisine}</p><div className="restaurant-meta">◷ {r.delivery_mins} min · {r.campus_zone}</div><button className="outline-btn" onClick={() => createAlert(r.id)}>＋ Alert me when open</button></article>)}</div></section><section className="surface-card"><div className="section-heading"><div><div className="eyebrow muted">YOUR SAVED ALERTS</div><h2>Alert <em>centre.</em></h2></div><span className="status-pill">{alerts.length} SAVED</span></div>{alerts.length ? alerts.map(a => <div className="alert-row" key={a.id}><div><b>{a.restaurant_name}</b><small>{a.notify_type.replaceAll('_',' ')} · {a.is_active ? 'Active' : 'Paused'}</small></div><button className="subtle-btn" onClick={async () => { await request(`/api/alerts/${a.id}?user_id=${USER}`, { method: 'DELETE' }); setAlerts(await request(`/api/alerts?user_id=${USER}`)) }}>Remove</button></div>) : <p className="muted-text">No alerts saved yet. Add an alert from a restaurant above.</p>}<p className="fine-print">Prototype note: alerts are stored in the app. Push notifications and SMS are not configured.</p></section></>}
        {tab === 'chef' && <><PageIntro eyebrow="YOUR PERSONAL FOOD ASSISTANT" title={<>Meet your <em>Campus Chef.</em></>} desc="Tell us what you're craving. Get ideas that fit your budget and preferences."/><div className="ai-layout"><section className="chat-panel"><div className="chat-header"><div className="chef-avatar">✦</div><div><b>Campus Chef</b><small><span className="live-dot"/> Ready to help</small></div><span className="ai-tag">AI ASSISTANT</span></div><div className="chat-messages">{aiMessages.map((m,i) => <div key={i} className={`chat-bubble ${m.role}`}>{m.text}</div>)}</div><div className="chat-compose"><input value={aiPrompt} onChange={e => setAiPrompt(e.target.value)} onKeyDown={e => e.key === 'Enter' && askChef()} placeholder="Ask for a meal, budget or craving…"/><button onClick={askChef}>↑</button></div><small className="fine-print">AI responses depend on your Gemini API configuration. Local fallback may be used.</small></section><section className="surface-card recommendation-panel"><div className="card-kicker">SMART PICKS FOR YOU</div><h3>Today's recommendations</h3><p>Based on your student profile and budget.</p><button className="primary-btn" onClick={getRecommendations}>Find my food ↗</button>{recommendations.map(x => <div className="recommendation" key={x.id}><div><b>{x.name}</b><small>{x.restaurant_name} · {x.match_reason || 'Recommended for you'}</small></div><strong>{money(x.price)}</strong></div>)}</section></div></>}
        {tab === 'orders' && <><PageIntro eyebrow="YOUR CAMPUSBITES" title={<>Good food, <em>good memories.</em></>} desc="Your recent prototype orders in one place."/><section className="surface-card"><div className="section-heading"><div><div className="eyebrow muted">ORDER HISTORY</div><h2>Recent <em>orders.</em></h2></div><span className="status-pill">{orders.length} ORDERS</span></div>{orders.length ? orders.map(o => <div className="order-row" key={o.id}><div className="order-icon">🍱</div><div className="order-main"><b>{o.restaurant_name}</b><small>{o.id} · {new Date(o.created_at).toLocaleString()}</small><small>{(o.items || []).map(x => `${x.item_name} × ${x.quantity}`).join(', ')}</small></div><div className="order-end"><b>{money(o.total)}</b><span className="status-pill">{o.status}</span></div></div>) : <div className="empty-state">No orders yet. Find a campus favourite and place your first prototype order.</div>}<p className="fine-print">These are local prototype records, not real Swiggy orders.</p></section></>}
        {tab === 'profile' && profile && <><PageIntro eyebrow="MAKE IT YOURS" title={<>Your campus. <em>Your taste.</em></>} desc="Personalize your CampusBite experience."/><section className="surface-card profile-form"><div className="profile-head"><div className="profile-large">{profile.name?.slice(0,1)}</div><div><h3>{profile.name}</h3><p>{profile.campus_name}</p></div></div><div className="form-grid"><div><label>Your name</label><input className="field" value={profile.name || ''} onChange={e => setProfile({ ...profile, name: e.target.value })}/></div><div><label>Hostel block</label><select className="field" value={profile.hostel_block || ''} onChange={e => setProfile({ ...profile, hostel_block: e.target.value })}>{blocks.map(b => <option key={b.id} value={b.name}>{b.name}</option>)}</select></div><div><label>Food budget (₹)</label><input className="field" type="number" min="50" value={profile.default_budget || 200} onChange={e => setProfile({ ...profile, default_budget: Number(e.target.value) })}/></div><div><label>Dietary preference</label><select className="field" value={profile.dietary_pref || 'all'} onChange={e => setProfile({ ...profile, dietary_pref: e.target.value })}><option value="all">No preference</option><option value="veg">Vegetarian</option><option value="non-veg">Non-vegetarian</option></select></div><div><label>Spice level</label><select className="field" value={profile.spice_level || 'medium'} onChange={e => setProfile({ ...profile, spice_level: e.target.value })}><option value="mild">Mild</option><option value="medium">Medium</option><option value="spicy">Spicy</option></select></div></div><button className="primary-btn" onClick={saveProfile}>Save preferences ↗</button></section></>}
      </div>
      <footer className="footer"><span>© 2026 SWIGGY 3.0 · CAMPUSBITE</span><span>MADE FOR THE CAMPUS COMMUNITY <b>✳</b></span></footer>
    </main>
  </div>
}

function AuthScreen({ onAuthenticated }) {
  const [phone, setPhone] = useState('')
  const [name, setName] = useState('')
  const [otp, setOtp] = useState('')
  const [sent, setSent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const sendOtp = async e => {
    e.preventDefault(); setBusy(true); setError(''); setMessage('')
    try { const result = await request('/api/auth/send-otp', { method: 'POST', body: JSON.stringify({ phone }) }); setSent(true); setMessage(`${result.message} Demo OTP: ${result.demo_otp}`) }
    catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  const verify = async e => {
    e.preventDefault(); setBusy(true); setError('')
    try { const result = await request('/api/auth/verify-otp', { method: 'POST', body: JSON.stringify({ phone, otp, name: name || 'Campus Student' }) }); localStorage.setItem('campusbite_token', result.access_token); onAuthenticated(result.user) }
    catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return <div className="auth-page"><div className="auth-card"><div className="auth-brand"><div className="brand-mark">S</div><div><b>swiggy<span> 3.0</span></b><small>CAMPUS EDITION</small></div></div><div className="auth-visual"><span>🍜</span><div><b>Good food. Great campus vibes.</b><small>Your campus cravings, one sign-in away.</small></div></div><div className="eyebrow muted">WELCOME TO CAMPUSBITE</div><h1>{sent ? 'Verify your number' : 'Login or sign up'}</h1><p className="auth-sub">{sent ? `Enter the OTP sent to +91 ${phone}.` : 'Enter your mobile number to continue with your campus food experience.'}</p>
    {!sent ? <form onSubmit={sendOtp}><label>Mobile number</label><div className="phone-field"><span>🇮🇳 +91</span><input value={phone} onChange={e => setPhone(e.target.value.replace(/\D/g,'').slice(0,10))} placeholder="10-digit mobile number" inputMode="numeric" required minLength={10} maxLength={10}/></div><label>Your name (for new account)</label><input className="field" value={name} onChange={e => setName(e.target.value)} placeholder="Enter your name"/><button className="primary-btn auth-submit" disabled={busy}>{busy ? 'Please wait…' : 'Continue →'}</button></form> : <form onSubmit={verify}><label>6-digit OTP</label><input className="field otp-field" value={otp} onChange={e => setOtp(e.target.value.replace(/\D/g,'').slice(0,6))} placeholder="Enter OTP" inputMode="numeric" maxLength={6} required/><button className="primary-btn auth-submit" disabled={busy}>{busy ? 'Verifying…' : 'Verify & continue →'}</button><button type="button" className="text-btn auth-back" onClick={() => { setSent(false); setOtp(''); setMessage('') }}>Change mobile number</button></form>}
    {message && <div className="auth-message">{message}</div>}{error && <div className="auth-error">{error}</div>}<small className="auth-terms">By continuing, you agree to the CampusBite terms and privacy policy. Local demo authentication; SMS OTP is not connected.</small></div></div>
}

function PageIntro({ eyebrow, title, desc }) { return <div className="page-intro"><div className="eyebrow muted">{eyebrow}</div><h1>{title}</h1><p>{desc}</p></div> }

export default App
