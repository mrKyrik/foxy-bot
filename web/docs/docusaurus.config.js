// @ts-check
import {themes as prismThemes} from 'prism-react-renderer';

/** @type {import('@docusaurus/types').Config} */
const config = {
  title: 'Kumiho Bot',
  tagline: 'Kapsamlı Discord Bot Dokümantasyonu',
  favicon: 'img/favicon.ico',

  url: 'https://docs-foxy.duckdns.org',
  baseUrl: '/',

  organizationName: 'mrKyrik',
  projectName: 'kumiho-bot',

  onBrokenLinks: 'warn',
  onBrokenMarkdownLinks: 'warn',

  i18n: {
    defaultLocale: 'en',
    locales: ['en', 'tr'],
  },

  presets: [
    [
      'classic',
      /** @type {import('@docusaurus/preset-classic').Options} */
      ({
        docs: {
          sidebarPath: './sidebars.js',
          routeBasePath: '/', // Serve the docs at the site's root
        },
        blog: false, // Disable blog
        theme: {
          customCss: './src/css/custom.css',
        },
      }),
    ],
  ],

  themes: [
    [
      '@easyops-cn/docusaurus-search-local',
      /** @type {import('@easyops-cn/docusaurus-search-local').PluginOptions} */
      ({
        hashed: true,
        language: ['en', 'tr'],
        docsRouteBasePath: '/',
        indexBlog: false,
      }),
    ],
  ],

  themeConfig:
    /** @type {import('@docusaurus/preset-classic').ThemeConfig} */
    ({
      colorMode: {
        defaultMode: 'light',
        disableSwitch: false,
        respectPrefersColorScheme: true,
      },
      navbar: {
        title: 'Kumiho Bot',
        logo: {
          alt: 'Kumiho Bot Logo',
          src: 'img/logo.svg', // Will need to replace this later
        },
        items: [
          {
            type: 'localeDropdown',
            position: 'right',
          },
          {
            type: 'docSidebar',
            sidebarId: 'tutorialSidebar',
            position: 'left',
            label: 'Dokümantasyon',
          },
          {
            href: 'https://admin-foxy.duckdns.org',
            label: 'Admin Panel',
            position: 'right',
          },
          {
            href: 'https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands',
            label: '🤖 Sunucuna Ekle',
            position: 'right',
          },
          {
            href: 'https://github.com/mrKyrik/foxy-bot',
            label: 'GitHub',
            position: 'right',
          },
        ],
      },
      footer: {
        style: 'dark', // We'll override this in custom.css for Microsoft look
        links: [
          {
            title: 'Bağlantılar',
            items: [
              {
                label: 'Dokümantasyon',
                to: '/',
              },
              {
                label: 'Admin Panel',
                href: 'https://admin-foxy.duckdns.org',
              },
              {
                label: '🤖 Sunucuna Ekle',
                href: 'https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands',
              },
            ],
          },
        ],
        copyright: `Copyright © ${new Date().getFullYear()} Kumiho Bot. Docusaurus ile oluşturuldu.`,
      },
      prism: {
        theme: prismThemes.github,
        darkTheme: prismThemes.dracula,
      },
    }),
};

export default config;
