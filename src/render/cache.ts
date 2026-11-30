/**
 * Downloads each model once and keeps it, so the game and the creation screen share one copy and
 * a renderer can ask for a model every frame. Nothing is drawn until its own model is here.
 */
export class ModelCache<K, A> {
  private loads = new Map<K, Promise<A>>();
  private ready = new Map<K, A>();
  private failed = new Set<K>();

  constructor(private load: (key: K) => Promise<A>, private what: string) {}

  /** Starts the download if it hasn't begun; resolves once the model is loaded. */
  request(key: K): Promise<A> {
    let p = this.loads.get(key);
    if (!p) {
      p = this.load(key);
      p.then((asset) => { this.ready.set(key, asset); }, (err) => {
        this.failed.add(key);
        console.warn(`Could not load the ${this.what} ${String(key)}:`, err);
      });
      this.loads.set(key, p);
    }
    return p;
  }

  /** Starts every download at once, so models are usually in before anyone needs them. */
  preload(keys: Iterable<K>) {
    for (const key of keys) this.request(key).catch(() => {});
  }

  /** The loaded model; undefined while it is on its way; null if the download failed. */
  get(key: K): A | null | undefined {
    this.request(key).catch(() => {});
    return this.ready.get(key) ?? (this.failed.has(key) ? null : undefined);
  }
}
