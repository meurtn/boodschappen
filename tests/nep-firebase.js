// Nagemaakte Firebase voor de tests: een geheugen-Firestore met snapshots, zodat de echte Fire-laag getest wordt.
const D = globalThis.__db ||= {data:{}, subs:[], writes:0, commits:0, dubbel:false, traag:{}};
const kop = o => o === undefined ? o : JSON.parse(JSON.stringify(o));
const INC = Symbol("inc");
export const initializeApp = () => ({});
export const initializeFirestore = () => ({}), getFirestore = () => ({}), persistentLocalCache = () => ({}), persistentMultipleTabManager = () => ({});
export const collection = (_, p) => ({p}), doc = (_, p, id) => ({p, id}), increment = n => ({[INC]:n});
const snap = p => ({forEach:f => Object.entries(D.data[p] || {}).forEach(([id, v]) => f({id, data:() => kop(v)}))});
const meld = ps => new Set(ps).forEach(p => D.subs.filter(s => s.p === p).forEach(s => setTimeout(() => s.f(snap(p)), 0)));
const schrijf = (r, d, merge) => { const c = D.data[r.p] ||= {}, oud = merge ? c[r.id] || {} : {}, uit = {...oud};
  for (const [k, v] of Object.entries(d)) { if (v === undefined) throw new Error("undefined in " + r.p + "." + k); uit[k] = v && v[INC] !== undefined ? (oud[k] || 0) + v[INC] : kop(v); } c[r.id] = uit; D.writes++; };
export const setDoc = async (r, d, o) => { schrijf(r, d, o && o.merge); D.commits++; meld([r.p]); };
export const updateDoc = async (r, d) => { if (!(D.data[r.p] || {})[r.id]) throw {code:"not-found"}; schrijf(r, d, true); D.commits++; meld([r.p]); };
export const deleteDoc = async r => { delete (D.data[r.p] || {})[r.id]; D.writes++; D.commits++; meld([r.p]); };
export const writeBatch = () => { const q = []; return {set:(r, d, o) => q.push(() => { schrijf(r, d, o && o.merge); return r.p; }), delete:r => q.push(() => { delete (D.data[r.p] || {})[r.id]; D.writes++; return r.p; }),
  commit:async () => { const ps = q.map(f => f()); D.commits++; meld(ps); }}; };
export const onSnapshot = (c, f) => { const s = {p:c.p, f}; D.subs.push(s); const t = D.traag[c.p] || 0; setTimeout(() => { f(snap(c.p)); if (D.dubbel) setTimeout(() => f(snap(c.p)), 1); }, t); return () => { D.subs = D.subs.filter(x => x !== s); }; };
export const disableNetwork = async () => {}, enableNetwork = async () => {};
export const getAuth = () => ({});
export const onAuthStateChanged = (_, f) => setTimeout(() => f({displayName:"Test Persoon", email:"test@example.com", getIdToken:async () => "x.y.z"}), 5);
export class GoogleAuthProvider { setCustomParameters(){} }
export const signInWithPopup = async () => {}, signInWithRedirect = async () => {}, signOut = async () => {};
