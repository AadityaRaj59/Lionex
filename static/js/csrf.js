(function () {
    const originalFetch = window.fetch;

    window.fetch = function (input, init = {}) {
        const options = { ...init };
        const method = String(options.method || "GET").toUpperCase();

        if (!["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
            return originalFetch.call(this, input, options);
        }

        const requestUrl = typeof input === "string"
            ? new URL(input, window.location.href)
            : input.url
                ? new URL(input.url, window.location.href)
                : new URL(window.location.href);

        if (requestUrl.origin !== window.location.origin) {
            return originalFetch.call(this, input, options);
        }

        const meta = document.querySelector('meta[name="csrf-token"]');
        const token = meta ? meta.getAttribute("content") : null;

        if (token) {
            options.headers = new Headers(options.headers || {});
            options.headers.set("X-CSRFToken", token);
        }

        return originalFetch.call(this, input, options);
    };
})();
