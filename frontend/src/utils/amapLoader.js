/**
 * 动态加载高德 JS API，并在 Key 失效时给出明确错误。
 * Key 优先级：VITE_AMAP_WEB_KEY > 与后端 REST Key 同步的默认值
 */
const DEFAULT_AMAP_KEY = '143117d600102600e70696533eb39a5b'
const AMAP_SCRIPT_ID = 'amap-jsapi-script'
const DEFAULT_PLUGINS = ['AMap.AutoComplete', 'AMap.Driving', 'AMap.Geocoder']

let loadPromise = null

const waitForAmapReady = (timeoutMs = 10000) =>
  new Promise((resolve, reject) => {
    const startedAt = Date.now()
    const timer = window.setInterval(() => {
      if (window.AMap) {
        window.clearInterval(timer)
        resolve(window.AMap)
        return
      }
      if (Date.now() - startedAt >= timeoutMs) {
        window.clearInterval(timer)
        reject(
          new Error(
            '高德地图 JS API 未就绪：API Key 可能已失效或被回收，请在控制台申请新的 Web 端 Key 并配置 VITE_AMAP_WEB_KEY'
          )
        )
      }
    }, 100)
  })

/**
 * @returns {Promise<typeof window.AMap>}
 */
export function loadAmap(options = {}) {
  if (typeof window !== 'undefined' && window.AMap) {
    return Promise.resolve(window.AMap)
  }

  if (loadPromise) {
    return loadPromise
  }

  const key = options.key || import.meta.env.VITE_AMAP_WEB_KEY || DEFAULT_AMAP_KEY
  const plugins = options.plugins || DEFAULT_PLUGINS

  loadPromise = new Promise((resolve, reject) => {
    const existing = document.getElementById(AMAP_SCRIPT_ID)

    if (existing) {
      waitForAmapReady(options.timeoutMs).then(resolve).catch((error) => {
        loadPromise = null
        reject(error)
      })
      return
    }

    const script = document.createElement('script')
    script.id = AMAP_SCRIPT_ID
    script.type = 'text/javascript'
    script.src = `https://webapi.amap.com/maps?v=2.0&key=${encodeURIComponent(key)}&plugin=${plugins.join(',')}`
    script.onload = () => {
      waitForAmapReady(options.timeoutMs ?? 8000).then(resolve).catch((error) => {
        loadPromise = null
        reject(error)
      })
    }
    script.onerror = () => {
      loadPromise = null
      reject(new Error('高德地图脚本网络加载失败，请检查网络连接'))
    }
    document.head.appendChild(script)
  })

  return loadPromise
}

export default loadAmap
