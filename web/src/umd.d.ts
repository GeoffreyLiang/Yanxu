// ReactDOM 的浏览器发行版在同一全局对象上暴露 client API。
declare namespace ReactDOM {
  const createRoot: typeof import('react-dom/client').createRoot
}
