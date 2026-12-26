import { defineConfig } from 'vitepress';

const SITE_URL = 'https://liberatti.github.io/ipxa/';

const JSON_LD = {
  '@context': 'https://schema.org',
  '@graph': [
    {
      '@type': 'SoftwareApplication',
      '@id': `${SITE_URL}#software`,
      name: 'IPXA',
      applicationCategory: 'SecurityApplication',
      operatingSystem: 'Linux, Docker, Rocky Linux, Ubuntu',
      description: 'High-performance, private threat intelligence platform providing instant IP reputation queries, GeoIP/ASN lookups, and 20+ RBL threat feed orchestrations.',
      url: SITE_URL,
      image: `${SITE_URL}assets/screenshot-01.png`,
      license: 'https://opensource.org/licenses/Apache-2.0',
      softwareVersion: 'v1.0.13',
      author: {
        '@type': 'Person',
        name: 'Gustavo Liberatti',
        url: 'https://github.com/liberatti'
      },
      offers: {
        '@type': 'Offer',
        price: '0',
        priceCurrency: 'USD'
      }
    },
    {
      '@type': 'WebSite',
      '@id': `${SITE_URL}#website`,
      url: SITE_URL,
      name: 'IPXA',
      description: 'IP Reputation & Network Intelligence Monitoring Documentation and User Guide.',
      inLanguage: ['en-US', 'pt-BR'],
      publisher: {
        '@type': 'Person',
        name: 'Gustavo Liberatti'
      }
    }
  ]
};

export default defineConfig({
  base: '/ipxa/',
  outDir: '../dist',
  cleanUrls: true,
  lastUpdated: false,
  sitemap: {
    hostname: SITE_URL
  },

  head: [
    ['link', { rel: 'icon', type: 'image/x-icon', href: '/ipxa/favicon.ico' }],
    ['link', { rel: 'icon', type: 'image/png', sizes: '32x32', href: '/ipxa/assets/icon-32x32.png' }],
    ['link', { rel: 'icon', type: 'image/png', sizes: '192x192', href: '/ipxa/assets/icon-192x192.png' }],
    ['link', { rel: 'apple-touch-icon', sizes: '180x180', href: '/ipxa/assets/icon-180x180.png' }],
    ['meta', { name: 'theme-color', content: '#001b2e' }],
    ['meta', { name: 'robots', content: 'index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1' }],
    ['meta', { name: 'google-site-verification', content: 'LLhkyFmThhjOw4GsRmUomfeNg0bQkyuB3e0rt-XeME0' }],
    ['meta', { property: 'og:type', content: 'website' }],
    ['meta', { property: 'og:site_name', content: 'IPXA' }],
    ['meta', { property: 'og:image', content: `${SITE_URL}assets/screenshot-01.png` }],
    ['meta', { name: 'twitter:card', content: 'summary_large_image' }],
    ['meta', { name: 'twitter:image', content: `${SITE_URL}assets/screenshot-01.png` }],
    ['script', { type: 'application/ld+json' }, JSON.stringify(JSON_LD)],
    ['script', { async: '', src: 'https://www.googletagmanager.com/gtag/js?id=G-DPCJNMCCQH' }],
    ['script', {}, "window.dataLayer = window.dataLayer || []; function gtag(){dataLayer.push(arguments);} gtag('js', new Date()); gtag('config', 'G-DPCJNMCCQH');"]
  ],

  transformPageData(pageData) {
    const canonicalPath = pageData.relativePath
      .replace(/(^|\/)index\.md$/, '$1')
      .replace(/\.md$/, '');
    const pageUrl = `${SITE_URL}${canonicalPath}`;
    const baseRel = canonicalPath.replace(/^pt\/?/, '');
    const enUrl = `${SITE_URL}${baseRel}`;
    const ptUrl = `${SITE_URL}pt/${baseRel}`;
    const isPt = pageData.relativePath.startsWith('pt/');
    const defaultTitle = 'IPXA — IP Reputation & Network Intelligence Platform';
    const defaultDesc = isPt
      ? 'Plataforma privada de inteligência de ameaças com consultas instantâneas de reputação de IP, GeoIP/ASN e orquestração de mais de 20 feeds RBL.'
      : 'High-performance, private threat intelligence platform with instant IP reputation queries, GeoIP/ASN lookups, and 20+ RBL threat feed orchestrations.';

    const pageTitle = pageData.title ? `${pageData.title} | IPXA` : defaultTitle;
    const pageDesc = pageData.description || defaultDesc;

    pageData.frontmatter.head ??= [];
    pageData.frontmatter.head.push(
      ['link', { rel: 'canonical', href: pageUrl }],
      ['link', { rel: 'alternate', hreflang: 'en', href: enUrl }],
      ['link', { rel: 'alternate', hreflang: 'pt-BR', href: ptUrl }],
      ['link', { rel: 'alternate', hreflang: 'x-default', href: enUrl }],
      ['meta', { property: 'og:url', content: pageUrl }],
      ['meta', { property: 'og:title', content: pageTitle }],
      ['meta', { property: 'og:description', content: pageDesc }],
      ['meta', { property: 'og:locale', content: isPt ? 'pt_BR' : 'en_US' }],
      ['meta', { property: 'og:locale:alternate', content: isPt ? 'en_US' : 'pt_BR' }],
      ['meta', { name: 'twitter:title', content: pageTitle }],
      ['meta', { name: 'twitter:description', content: pageDesc }]
    );
  },

  themeConfig: {
    logo: { src: '/assets/logo.png', alt: 'IPXA Logo' },
    siteTitle: 'IPXA',
    search: {
      provider: 'local'
    },
    socialLinks: [
      { icon: 'github', link: 'https://github.com/liberatti/ipxa' }
    ]
  },

  locales: {
    root: {
      label: 'English',
      lang: 'en-US',
      title: 'IPXA',
      description: 'IP Reputation & Network Intelligence Platform',
      themeConfig: {
        nav: [
          { text: 'Home', link: '/' },
          { text: 'User Guide', link: '/guide/getting-started' },
          { text: 'Releases', link: 'https://github.com/liberatti/ipxa/releases' },
          { text: 'Sponsor', link: 'https://github.com/sponsors/liberatti' }
        ],
        sidebar: {
          '/guide/': [
            {
              text: 'Getting Started',
              items: [
                { text: 'Introduction & Quick Start', link: '/guide/getting-started' },
                { text: 'Threat Feeds & GeoIP', link: '/guide/feeds-geoip' }
              ]
            },
            {
              text: 'Integration & API',
              items: [
                { text: 'REST API Reference', link: '/guide/api-reference' },
                { text: 'Edge Server Hooks', link: '/guide/edge-hooks' }
              ]
            },
            {
              text: 'Performance',
              items: [
                { text: 'Benchmarks & Load Tests', link: '/guide/benchmarks' }
              ]
            }
          ]
        },
        footer: {
          message: 'Released under the Apache-2.0 License.',
          copyright: 'Copyright © 2026 IPXA — Gustavo Liberatti'
        }
      }
    },

    pt: {
      label: 'Português',
      lang: 'pt-BR',
      link: '/pt/',
      title: 'IPXA',
      description: 'Plataforma de Reputação de IP & Inteligência de Rede',
      themeConfig: {
        nav: [
          { text: 'Início', link: '/pt/' },
          { text: 'Guia do Usuário', link: '/pt/guide/getting-started' },
          { text: 'Releases', link: 'https://github.com/liberatti/ipxa/releases' },
          { text: 'Patrocinar', link: 'https://github.com/sponsors/liberatti' }
        ],
        sidebar: {
          '/pt/guide/': [
            {
              text: 'Primeiros Passos',
              items: [
                { text: 'Introdução & Início Rápido', link: '/pt/guide/getting-started' },
                { text: 'Feeds de Ameaças & GeoIP', link: '/pt/guide/feeds-geoip' }
              ]
            },
            {
              text: 'Integração & API',
              items: [
                { text: 'Referência da API REST', link: '/pt/guide/api-reference' },
                { text: 'Hooks de Servidor na Borda', link: '/pt/guide/edge-hooks' }
              ]
            },
            {
              text: 'Performance',
              items: [
                { text: 'Benchmarks & Testes de Carga', link: '/pt/guide/benchmarks' }
              ]
            }
          ]
        },
        outlineTitle: 'Nesta página',
        docFooter: {
          prev: 'Anterior',
          next: 'Próximo'
        },
        returnToTopLabel: 'Voltar ao topo',
        sidebarMenuLabel: 'Menu',
        darkModeSwitchLabel: 'Tema',
        langMenuLabel: 'Idioma',
        footer: {
          message: 'Distribuído sob a licença Apache-2.0.',
          copyright: 'Copyright © 2026 IPXA — Gustavo Liberatti'
        }
      }
    }
  }
});
