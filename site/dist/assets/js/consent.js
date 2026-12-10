/* Cookie consent (vanilla-cookieconsent v3, self-hosted) wired to Google consent mode v2.
   Defaults are set to denied inline in the head, before any Google tag. */
{
  const gtagUpdate = granted => {
    if (typeof window.gtag !== 'function') return;
    window.gtag('consent', 'update', { analytics_storage: granted ? 'granted' : 'denied' });
  };
  const sync = () => gtagUpdate(CookieConsent.acceptedCategory('analytics'));

  CookieConsent.run({
    revision: 1,
    guiOptions: {
      consentModal: { layout: 'box inline', position: 'bottom left', equalWeightButtons: true, flipButtons: false },
      preferencesModal: { layout: 'box', equalWeightButtons: true, flipButtons: false }
    },
    categories: {
      necessary: { enabled: true, readOnly: true },
      analytics: {
        autoClear: { cookies: [{ name: /^_ga/ }, { name: '_gid' }] }
      }
    },
    onFirstConsent: sync,
    onConsent: sync,
    onChange: sync,
    language: {
      default: 'en',
      translations: {
        en: {
          consentModal: {
            title: 'Cookies on thecankey.com',
            description: 'We use analytics cookies to see which pages help aircraft engineers most. They are only set if you accept. Read the <a href="' + (window.TCK_COOKIE_URL || '/cookie-policy/') + '">cookie policy</a>.',
            acceptAllBtn: 'Accept',
            acceptNecessaryBtn: 'Deny',
            showPreferencesBtn: 'Preferences'
          },
          preferencesModal: {
            title: 'Cookie preferences',
            acceptAllBtn: 'Accept all',
            acceptNecessaryBtn: 'Deny all',
            savePreferencesBtn: 'Save my choice',
            closeIconLabel: 'Close',
            sections: [
              { description: 'Choose which cookies we may use. You can change this at any time with the Cookie settings link at the bottom of every page.' },
              { title: 'Strictly necessary', description: 'Needed for the site and the shop to work, such as your cart and your cookie choice. Always on.', linkedCategory: 'necessary' },
              { title: 'Analytics', description: 'Google Analytics 4: anonymous statistics on which pages are read and how visitors find us.', linkedCategory: 'analytics' }
            ]
          }
        }
      }
    }
  });
}
