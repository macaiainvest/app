(() => {
  const supportedLanguages = ["it", "en", "fr"];
  const root = document.body.dataset.languageRoot === "";

  if (!root) return;

  const languages = navigator.languages || [navigator.language];
  const preferredLanguage = languages
    .map((language) => language.toLowerCase().split("-")[0])
    .find((language) => supportedLanguages.includes(language));

  window.location.replace(`./${preferredLanguage || "it"}/`);
})();
