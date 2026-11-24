"use strict";

addEventListener("message", function start(event) {
  if (event.source !== parent || event.data !== "learning-hub:worksheet" || event.ports.length !== 1) return;
  removeEventListener("message", start);
  const port = event.ports[0];
  port.onmessage = event => {
    port.onmessage = null;
    const { kernel, input } = event.data;
    const url = URL.createObjectURL(new Blob([kernel], {type: "text/javascript"}));
    const worker = new Worker(url);
    port.onmessage = event => { if (event.data === "stop") worker.terminate(); };
    worker.onmessage = message => port.postMessage(message.data);
    worker.onerror = () => port.postMessage({error: "The worksheet runtime could not start."});
    worker.postMessage(input);
    URL.revokeObjectURL(url);
  };
  port.postMessage({ready: true});
});

parent.postMessage("learning-hub:worksheet-ready", "*");
