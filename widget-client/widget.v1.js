// Wrapped in a self invoking function so nothing declared here leaks
// into the global scope of whatever page embeds this widget.
(function () {
  var scriptTag = document.currentScript;
  var scriptUrl = new URL(scriptTag.src);
  var apiOrigin = scriptUrl.origin;
  var widgetId = scriptUrl.searchParams.get("id");

  if (!widgetId) {
    console.error("Widget embed is missing a ?id= parameter");
    return;
  }

  // Fetched fresh on every page load, deliberately short lived on the
  // server side, unlike this script file itself which is cached long.
  fetch(apiOrigin + "/widgets/" + widgetId + "/config")
    .then(function (response) {
      if (!response.ok) {
        throw new Error("Widget config request failed");
      }
      return response.json();
    })
    .then(renderWidget)
    .catch(function (error) {
      console.error("Failed to load widget", error);
    });

  function renderWidget(config) {
    var container = document.createElement("div");
    container.className = "flyrank-widget";

    var form = document.createElement("form");

    if (config.title) {
      var title = document.createElement("h3");
      title.textContent = config.title;
      form.appendChild(title);
    }

    if (config.description) {
      var description = document.createElement("p");
      description.textContent = config.description;
      form.appendChild(description);
    }

    // Mirrors the fixed field sets the backend validates against, a
    // signup widget asks for a name too, a cta popover only ever asks for email.
    if (config.type === "signup") {
      form.appendChild(makeField("name", "text", "Your name"));
    }
    form.appendChild(makeField("email", "email", "Your email"));

    // Positioned off screen rather than display none, some bots skip
    // fields hidden that obviously, a human never sees this either way.
    var honeypot = document.createElement("input");
    honeypot.type = "text";
    honeypot.name = "honeypot";
    honeypot.autocomplete = "off";
    honeypot.tabIndex = -1;
    honeypot.style.position = "absolute";
    honeypot.style.left = "-5000px";
    form.appendChild(honeypot);

    var submitButton = document.createElement("button");
    submitButton.type = "submit";
    submitButton.textContent = config.button_text || "Submit";
    form.appendChild(submitButton);

    var statusMessage = document.createElement("p");
    statusMessage.className = "flyrank-widget-status";
    form.appendChild(statusMessage);

    form.addEventListener("submit", function (event) {
      event.preventDefault();
      submitForm(config, form, statusMessage);
    });

    container.appendChild(form);
    // Inserted right after the script tag itself, so the customer
    // never has to add a placeholder element, the single script line stays enough.
    scriptTag.insertAdjacentElement("afterend", container);
  }

  function makeField(name, type, placeholder) {
    var input = document.createElement("input");
    input.type = type;
    input.name = name;
    input.placeholder = placeholder;
    input.required = true;
    return input;
  }

  function submitForm(config, form, statusMessage) {
    var formData = {};
    var honeypotValue = "";

    Array.prototype.forEach.call(form.elements, function (field) {
      if (!field.name) return;
      if (field.name === "honeypot") {
        honeypotValue = field.value;
      } else {
        formData[field.name] = field.value;
      }
    });

    fetch(apiOrigin + "/submissions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        widget_id: config.id,
        form_data: formData,
        honeypot: honeypotValue,
      }),
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("Submission failed");
        }
        statusMessage.textContent = "Thank you, your submission was received.";
        form.reset();
      })
      .catch(function () {
        statusMessage.textContent = "Something went wrong, please try again.";
      });
  }
})();