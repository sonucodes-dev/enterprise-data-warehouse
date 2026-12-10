import CodeMirror from '@uiw/react-codemirror'
import { sql, PostgreSQL } from '@codemirror/lang-sql'
import { EditorView, keymap } from '@codemirror/view'

import {
  HighlightStyle,
  syntaxHighlighting,
} from '@codemirror/language'

import { tags } from '@lezer/highlight'


const monochromeHighlight = HighlightStyle.define([
  {
    tag: tags.keyword,
    color: 'var(--foreground)',
    fontWeight: '700',
  },
  {
    tag: tags.string,
    color: 'var(--text-secondary)',
  },
  {
    tag: tags.number,
    color: 'var(--foreground)',
  },
  {
    tag: tags.comment,
    color: 'var(--text-muted)',
    fontStyle: 'italic',
  },
  {
    tag: tags.operator,
    color: 'var(--text-secondary)',
  },
  {
    tag: tags.variableName,
    color: 'var(--foreground)',
  },
])

const editorTheme = EditorView.theme({
  '&': {
    backgroundColor: 'var(--background)',
    color: 'var(--foreground)',
    fontSize: '13px',
  },
  '.cm-scroller': {
    fontFamily: 'var(--font-code)',
    lineHeight: '1.9',
  },
  '.cm-content': {
    caretColor: 'var(--foreground)',
    padding: '18px 0',
  },
  '.cm-gutters': {
    backgroundColor: 'var(--background)',
    color: 'var(--text-muted)',
    borderRight: '1px solid var(--border)',
  },
  '.cm-activeLine': {
    backgroundColor: 'var(--surface-hover)',
  },
  '.cm-activeLineGutter': {
    backgroundColor: 'var(--surface-hover)',
  },
  '.cm-cursor': {
    borderLeftColor: 'var(--foreground)',
  },
  '&.cm-focused .cm-selectionBackground': {
    backgroundColor: 'var(--surface-active)',
  },
})

interface Props {
  value: string
  onChange: (value: string) => void
  onRun: () => void
  disabled: boolean
}

export default function SqlEditor({
  value,
  onChange,
  onRun,
  disabled,
}: Props) {
  

  return (
    <CodeMirror
      value={value}
      height="330px"
      theme="none"
      editable={!disabled}
      onChange={onChange}
      basicSetup={{
        lineNumbers: true,
        highlightActiveLine: true,
        foldGutter: false,
        bracketMatching: true,
        autocompletion: true,
      }}
      extensions={[
        sql({ dialect: PostgreSQL }),
        editorTheme,
        syntaxHighlighting(monochromeHighlight),
        keymap.of([
          {
            key: 'Mod-Enter',
            run: () => {
              if (!disabled) onRun()
              return true
            },
          },
        ]),
      ]}
    />
  )
}

