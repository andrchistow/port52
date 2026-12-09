let worker = null;
let sequence = 0;
const CDN = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js";

function createWorker() {
  const source = `
    let pyodide = null;
    self.onmessage = async (event) => {
      const {id, code, stdin} = event.data;
      try {
        if (!pyodide) {
          importScripts(${JSON.stringify(CDN)});
          pyodide = await loadPyodide();
        }
        let stdout = "";
        let stderr = "";
        pyodide.setStdout({batched: (text) => { stdout += text + "\\n"; }});
        pyodide.setStderr({batched: (text) => { stderr += text + "\\n"; }});
        const lines = Array.isArray(stdin) ? [...stdin] : [];
        pyodide.setStdin({stdin: () => (lines.length ? String(lines.shift()) : "")});
        await pyodide.runPythonAsync(code);
        self.postMessage({id, ok: true, stdout, stderr});
      } catch (error) {
        self.postMessage({id, ok: false, error: String(error)});
      }
    };
  `;
  return new Worker(URL.createObjectURL(new Blob([source], {type: "text/javascript"})));
}

export function runPython(code, stdin = [], timeoutMs = 8000) {
  if (!worker) worker = createWorker();
  const id = ++sequence;
  return new Promise((resolve) => {
    let finished = false;
    const timer = setTimeout(() => {
      if (finished) return;
      finished = true;
      worker.terminate();
      worker = null;
      resolve({ok: false, timeout: true, stdout: "", stderr: "", error: "Время выполнения истекло."});
    }, timeoutMs);

    const onMessage = (event) => {
      if (event.data?.id !== id) return;
      finished = true;
      clearTimeout(timer);
      worker.removeEventListener("message", onMessage);
      resolve(event.data);
    };
    worker.addEventListener("message", onMessage);
    worker.postMessage({id, code, stdin});
  });
}

export function warmUp() {
  if (!worker) worker = createWorker();
}
