import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

const sidebars: SidebarsConfig = {
  docs: [
    {type: 'doc', id: 'index', label: 'Introduction'},
    'getting-started',
    'architecture',
    {
      type: 'category',
      label: 'Core',
      collapsed: false,
      items: [
        'core/dependency-injection',
        'core/result',
        'core/configuration',
        'core/events',
        'core/logging',
        'core/shutdown',
      ],
    },
    {
      type: 'category',
      label: 'Web',
      collapsed: false,
      items: [
        'web/routing',
        'web/binding',
        'web/responses',
        'web/middleware',
        'web/http-clients',
        'web/webserver',
      ],
    },
    {
      type: 'category',
      label: 'Features',
      collapsed: false,
      items: [
        'validation',
        'serialization',
        'websockets',
        'openapi',
        'actuator',
        'hot-reloading',
      ],
    },
    {
      type: 'category',
      label: 'Data and build',
      collapsed: false,
      items: ['data', 'codegen', 'gradle-plugin', 'forgery', 'templates'],
    },
    {
      type: 'category',
      label: 'Reference',
      collapsed: false,
      items: ['reference/modules'],
    },
  ],
};

export default sidebars;
