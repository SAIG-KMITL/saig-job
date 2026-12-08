import { Lexer, type MarkedExtension } from 'marked';

// ============================
// Config
// ============================

export const ALERT_CLASS = 'alert';
const TITLE_CLASS = 'alert-title';
const ICON_CLASS = 'alert-icon';
const ICON_SIZE = 20;
const MARKER = /^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\][ \t]*(?:\r?\n|$)/i;

// ============================
// Types
// ============================

interface AlertKind {
  title: string;
  icon: string;
}

// ============================
// State
// ============================

const KINDS: Record<string, AlertKind> = {
  NOTE: {
    title: 'Note',
    icon: '<path fill="currentColor" d="M11 17h2v-6h-2zm1.713-8.287Q13 8.425 13 8t-.288-.712T12 7t-.712.288T11 8t.288.713T12 9t.713-.288M12 22q-2.075 0-3.9-.788t-3.175-2.137T2.788 15.9T2 12t.788-3.9t2.137-3.175T8.1 2.788T12 2t3.9.788t3.175 2.137T21.213 8.1T22 12t-.788 3.9t-2.137 3.175t-3.175 2.138T12 22m0-2q3.35 0 5.675-2.325T20 12t-2.325-5.675T12 4T6.325 6.325T4 12t2.325 5.675T12 20m0-8"/>',
  },
  TIP: {
    title: 'Tip',
    icon: '<path fill="currentColor" d="M10.588 21.413Q10 20.825 10 20h4q0 .825-.587 1.413T12 22t-1.412-.587M8 19v-2h8v2zm.25-3q-1.725-1.025-2.738-2.75T4.5 9.5q0-3.125 2.188-5.312T12 2t5.313 2.188T19.5 9.5q0 2.025-1.012 3.75T15.75 16zm.6-2h6.3q1.125-.8 1.738-1.975T17.5 9.5q0-2.3-1.6-3.9T12 4T8.1 5.6T6.5 9.5q0 1.35.613 2.525T8.85 14M12 14"/>',
  },
  IMPORTANT: {
    title: 'Important',
    icon: '<path fill="currentColor" d="M12 17q.425 0 .713-.288T13 16t-.288-.712T12 15t-.712.288T11 16t.288.713T12 17m-1-4h2V7h-2zm-2.75 8L3 15.75v-7.5L8.25 3h7.5L21 8.25v7.5L15.75 21zm.85-2h5.8l4.1-4.1V9.1L14.9 5H9.1L5 9.1v5.8zm2.9-7"/>',
  },
  WARNING: {
    title: 'Warning',
    icon: '<path fill="currentColor" d="M1 21L12 2l11 19zm3.45-2h15.1L12 6zm8.263-1.287Q13 17.425 13 17t-.288-.712T12 16t-.712.288T11 17t.288.713T12 18t.713-.288M11 15h2v-5h-2zm1-2.5"/>',
  },
  CAUTION: {
    title: 'Caution',
    icon: '<path fill="currentColor" d="M12.713 16.713Q13 16.425 13 16t-.288-.712T12 15t-.712.288T11 16t.288.713T12 17t.713-.288M11 13h2V7h-2zm1 9q-2.075 0-3.9-.788t-3.175-2.137T2.788 15.9T2 12t.788-3.9t2.137-3.175T8.1 2.788T12 2t3.9.788t3.175 2.137T21.213 8.1T22 12t-.788 3.9t-2.137 3.175t-3.175 2.138T12 22m0-2q3.35 0 5.675-2.325T20 12t-2.325-5.675T12 4T6.325 6.325T4 12t2.325 5.675T12 20m0-8"/>',
  },
};

// ============================
// Helpers
// ============================

function alertClass(kind: string): string {
  return `${ALERT_CLASS} ${ALERT_CLASS}-${kind.toLowerCase()}`;
}

function alertHeader({ title, icon }: AlertKind): string {
  return `<div class="${TITLE_CLASS}"><svg class="${ICON_CLASS}" viewBox="0 0 24 24" width="${ICON_SIZE}" height="${ICON_SIZE}" aria-hidden="true">${icon}</svg>${title}</div>`;
}

// ============================
// Main logic
// ============================

export function githubAlerts(): MarkedExtension {
  return {
    renderer: {
      blockquote({ text }) {
        const match = MARKER.exec(text);
        if (!match) return false;
        const kind = match[1].toUpperCase();
        const body = this.parser.parse(Lexer.lex(text.slice(match[0].length)));
        return `<div class="${alertClass(kind)}">${alertHeader(KINDS[kind])}${body}</div>`;
      },
    },
  };
}
