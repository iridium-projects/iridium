import {themes as prismThemes} from 'prism-react-renderer';
import type {Config} from '@docusaurus/types';
import type * as Preset from '@docusaurus/preset-classic';

const config: Config = {
  title: 'Iridium',
  tagline: 'Hardwired Java. A small full-stack framework.',
  favicon: 'img/favicon.ico',

  url: 'https://iridium4j.io',
  baseUrl: '/',

  organizationName: 'iridium-projects',
  projectName: 'iridium-framework',

  onBrokenLinks: 'throw',
  markdown: {
    format: 'detect',
    hooks: {
      onBrokenMarkdownLinks: 'throw',
    },
  },

  i18n: {
    defaultLocale: 'en',
    locales: ['en'],
  },

  presets: [
    [
      'classic',
      {
        docs: {
          path: '../iridium-docs',
          routeBasePath: '/',
          sidebarPath: './sidebars.ts',
        },
        blog: false,
        theme: {
          customCss: './src/css/custom.css',
        },
      } satisfies Preset.Options,
    ],
  ],

  themeConfig: {
    image: 'img/logo.svg',
    navbar: {
      title: 'Iridium',
      logo: {
        alt: 'Iridium logo',
        src: 'img/logo.svg',
      },
      items: [
        {
          type: 'docSidebar',
          sidebarId: 'docs',
          position: 'left',
          label: 'Documentation',
        },
        {
          href: 'https://codeberg.org/iridium-projects/iridium-framework',
          label: 'Codeberg',
          position: 'right',
        },
      ],
    },
    footer: {
      style: 'dark',
      links: [
        {
          title: 'Documentation',
          items: [
            {label: 'Getting started', to: '/getting-started'},
            {label: 'Architecture', to: '/architecture'},
            {label: 'Module reference', to: '/reference/modules'},
          ],
        },
        {
          title: 'Project',
          items: [
            {
              label: 'Codeberg',
              href: 'https://codeberg.org/iridium-projects/iridium-framework',
            },
          ],
        },
      ],
      copyright: `Copyright © ${new Date().getFullYear()} Iridium.`,
    },
    prism: {
      theme: prismThemes.github,
      darkTheme: prismThemes.dracula,
      additionalLanguages: ['java', 'kotlin', 'yaml', 'bash', 'json', 'groovy'],
    },
    colorMode: {
      defaultMode: 'light',
      respectPrefersColorScheme: true,
    },
  } satisfies Preset.ThemeConfig,
};

export default config;
