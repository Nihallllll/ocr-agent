import { useEffect, useCallback, useRef, useState } from 'react';
import { CKEditor } from '@ckeditor/ckeditor5-react';
import {
  ClassicEditor,
  Essentials,
  Paragraph,
  Bold,
  Italic,
  Underline,
  Strikethrough,
  Subscript,
  Superscript,
  Code,
  Heading,
  Font,
  FontFamily,
  FontSize,
  FontColor,
  FontBackgroundColor,
  Alignment,
  List,
  ListProperties,
  TodoList,
  Indent,
  IndentBlock,
  BlockQuote,
  Link,
  Table,
  TableToolbar,
  TableProperties,
  TableCellProperties,
  TableColumnResize,
  Image,
  ImageCaption,
  ImageStyle,
  ImageToolbar,
  ImageUpload,
  ImageResize,
  MediaEmbed,
  HorizontalLine,
  PageBreak,
  FindAndReplace,
  Highlight,
  RemoveFormat,
  SpecialCharacters,
  SpecialCharactersEssentials,
  Undo,
  PasteFromOffice,
  TextTransformation,
  GeneralHtmlSupport,
  SourceEditing,
  WordCount,
  AutoLink,
  Autoformat,
  CodeBlock,
  HtmlEmbed,
} from 'ckeditor5';

import 'ckeditor5/ckeditor5.css';
import 'katex/dist/katex.min.css';
import katex from 'katex';

import { Save, Loader2, FileText, FileDown } from 'lucide-react';
import { useStore } from '../store';
import { pageApi } from '../api';
import WordExportDialog from './WordExportDialog';

// Define editor type
type EditorType = ClassicEditor;

const CKEditorPanel = () => {
  const editorRef = useRef<EditorType | null>(null);
  const [wordCount, setWordCount] = useState({ words: 0, characters: 0 });
  const [showWordExport, setShowWordExport] = useState(false);
  
  const {
    editorContent,
    setEditorContent,
    currentDocument,
    currentPageId,
    isSaving,
    setIsSaving,
    darkMode,
  } = useStore();

  // Listen for insert events from ExtractionBox
  useEffect(() => {
    const handleInsert = (event: CustomEvent) => {
      if (!editorRef.current) return;

      const { content, isLatex } = event.detail;
      
      const editor = editorRef.current;
      
      if (isLatex && content) {
        // For LaTeX content, render with KaTeX and insert as HtmlEmbed
        try {
          // Render LaTeX to HTML using KaTeX
          const renderedHtml = katex.renderToString(content, {
            throwOnError: false,
            displayMode: true,
            strict: false,
            trust: true,
          });
          
          // Create a wrapper div with styling and data attribute to store original LaTeX
          const formulaHtml = `<div class="formula-block" style="text-align: center; padding: 1.5em; margin: 1em 0; background: linear-gradient(to right, #f8f9fa, #fff, #f8f9fa); border: 1px solid #e9ecef; border-radius: 12px; box-shadow: 0 2px 4px rgba(0,0,0,0.05);" data-latex="${encodeURIComponent(content)}">${renderedHtml}</div>`;
          
          // Use the htmlEmbed to insert raw HTML
          editor.model.change((writer) => {
            const root = editor.model.document.getRoot();
            if (root) {
              // Insert at the end of the document
              const insertPosition = writer.createPositionAt(root, 'end');
              
              // Create rawHtml element
              const rawHtmlElement = writer.createElement('rawHtml', {
                value: formulaHtml
              });
              
              writer.insert(rawHtmlElement, insertPosition);
            }
          });
          
          // Focus the editor after insertion
          editor.editing.view.focus();
          
        } catch (e) {
          console.error('KaTeX render error:', e);
          // Fallback: insert as styled code block
          const currentData = editor.getData();
          const escapedContent = content.replace(/</g, '&lt;').replace(/>/g, '&gt;');
          editor.setData(currentData + `<p style="text-align: center; padding: 1em; background-color: #f8f9fa; border: 1px solid #e9ecef; border-radius: 8px;"><code>${escapedContent}</code></p>`);
        }
      } else {
        // Insert plain text as a paragraph
        const currentData = editor.getData();
        const escapedContent = content.replace(/</g, '&lt;').replace(/>/g, '&gt;');
        editor.setData(currentData + `<p>${escapedContent}</p>`);
        
        editor.model.change((writer) => {
          const root = editor.model.document.getRoot();
          if (root) {
            writer.setSelection(root, 'end');
          }
        });
        
        editor.editing.view.focus();
      }
    };

    window.addEventListener('insert-to-editor', handleInsert as EventListener);
    return () => {
      window.removeEventListener('insert-to-editor', handleInsert as EventListener);
    };
  }, []);

  // Save current page
  const handleSave = useCallback(async () => {
    if (!currentDocument || !editorRef.current) return;

    setIsSaving(true);
    try {
      const content = editorRef.current.getData();
      const plainText = extractPlainText(content);

      if (currentPageId) {
        // Update existing page
        await pageApi.update(
          currentDocument.id,
          currentPageId,
          content,
          undefined,
          plainText
        );
      } else {
        // Create new page
        await pageApi.create(
          currentDocument.id,
          content,
          undefined,
          plainText
        );
      }
    } catch (error) {
      console.error('Save error:', error);
    } finally {
      setIsSaving(false);
    }
  }, [currentDocument, currentPageId, setIsSaving]);

  // Extract plain text from HTML
  const extractPlainText = (html: string): string => {
    const div = document.createElement('div');
    div.innerHTML = html;
    return div.textContent || div.innerText || '';
  };

  // Editor configuration with all MS Word-like features
  const editorConfig = {
    licenseKey: 'GPL',
    plugins: [
      Essentials,
      Paragraph,
      Bold,
      Italic,
      Underline,
      Strikethrough,
      Subscript,
      Superscript,
      Code,
      Heading,
      Font,
      FontFamily,
      FontSize,
      FontColor,
      FontBackgroundColor,
      Alignment,
      List,
      ListProperties,
      TodoList,
      Indent,
      IndentBlock,
      BlockQuote,
      Link,
      Table,
      TableToolbar,
      TableProperties,
      TableCellProperties,
      TableColumnResize,
      Image,
      ImageCaption,
      ImageStyle,
      ImageToolbar,
      ImageUpload,
      ImageResize,
      MediaEmbed,
      HorizontalLine,
      PageBreak,
      FindAndReplace,
      Highlight,
      RemoveFormat,
      SpecialCharacters,
      SpecialCharactersEssentials,
      Undo,
      PasteFromOffice,
      TextTransformation,
      GeneralHtmlSupport,
      SourceEditing,
      WordCount,
      AutoLink,
      Autoformat,
      CodeBlock,
      HtmlEmbed,
    ],
    toolbar: {
      items: [
        'undo', 'redo',
        '|',
        'heading',
        '|',
        'fontFamily', 'fontSize',
        '|',
        'bold', 'italic', 'underline', 'strikethrough',
        '|',
        'fontColor', 'fontBackgroundColor', 'highlight',
        '|',
        'subscript', 'superscript', 'code',
        '|',
        'alignment',
        '|',
        'bulletedList', 'numberedList', 'todoList',
        '|',
        'outdent', 'indent',
        '|',
        'blockQuote', 'horizontalLine', 'pageBreak',
        '|',
        'link', 'insertTable', 'insertImage', 'mediaEmbed',
        '|',
        'specialCharacters', 'codeBlock', 'htmlEmbed',
        '|',
        'findAndReplace', 'removeFormat', 'sourceEditing',
      ],
      shouldNotGroupWhenFull: true,
    },
    heading: {
      options: [
        { model: 'paragraph' as const, title: 'Paragraph', class: 'ck-heading_paragraph' },
        { model: 'heading1' as const, view: 'h1', title: 'Heading 1', class: 'ck-heading_heading1' },
        { model: 'heading2' as const, view: 'h2', title: 'Heading 2', class: 'ck-heading_heading2' },
        { model: 'heading3' as const, view: 'h3', title: 'Heading 3', class: 'ck-heading_heading3' },
        { model: 'heading4' as const, view: 'h4', title: 'Heading 4', class: 'ck-heading_heading4' },
        { model: 'heading5' as const, view: 'h5', title: 'Heading 5', class: 'ck-heading_heading5' },
        { model: 'heading6' as const, view: 'h6', title: 'Heading 6', class: 'ck-heading_heading6' },
      ],
    },
    fontFamily: {
      options: [
        'default',
        'Arial, Helvetica, sans-serif',
        'Courier New, Courier, monospace',
        'Georgia, serif',
        'Lucida Sans Unicode, Lucida Grande, sans-serif',
        'Tahoma, Geneva, sans-serif',
        'Times New Roman, Times, serif',
        'Trebuchet MS, Helvetica, sans-serif',
        'Verdana, Geneva, sans-serif',
      ],
      supportAllValues: true,
    },
    fontSize: {
      options: [8, 9, 10, 11, 12, 14, 16, 18, 20, 22, 24, 26, 28, 36, 48, 72],
      supportAllValues: true,
    },
    fontColor: {
      columns: 5,
      documentColors: 10,
    },
    fontBackgroundColor: {
      columns: 5,
      documentColors: 10,
    },
    alignment: {
      options: ['left', 'center', 'right', 'justify'] as ('left' | 'center' | 'right' | 'justify')[],
    },
    list: {
      properties: {
        styles: true,
        startIndex: true,
        reversed: true,
      },
    },
    link: {
      addTargetToExternalLinks: true,
      defaultProtocol: 'https://',
    },
    table: {
      contentToolbar: [
        'tableColumn',
        'tableRow',
        'mergeTableCells',
        'tableProperties',
        'tableCellProperties',
      ],
    },
    image: {
      toolbar: [
        'imageTextAlternative',
        'toggleImageCaption',
        'imageStyle:inline',
        'imageStyle:block',
        'imageStyle:side',
        'linkImage',
      ],
    },
    highlight: {
      options: [
        { model: 'yellowMarker', class: 'marker-yellow', title: 'Yellow marker', color: 'var(--ck-highlight-marker-yellow)', type: 'marker' as 'marker' },
        { model: 'greenMarker', class: 'marker-green', title: 'Green marker', color: 'var(--ck-highlight-marker-green)', type: 'marker' as 'marker' },
        { model: 'pinkMarker', class: 'marker-pink', title: 'Pink marker', color: 'var(--ck-highlight-marker-pink)', type: 'marker' as 'marker' },
        { model: 'blueMarker', class: 'marker-blue', title: 'Blue marker', color: 'var(--ck-highlight-marker-blue)', type: 'marker' as 'marker' },
        { model: 'redPen', class: 'pen-red', title: 'Red pen', color: 'var(--ck-highlight-pen-red)', type: 'pen' as 'pen' },
        { model: 'greenPen', class: 'pen-green', title: 'Green pen', color: 'var(--ck-highlight-pen-green)', type: 'pen' as 'pen' },
      ],
    },
    htmlSupport: {
      allow: [
        {
          name: /.*/,
        },
      ],
    },
    htmlEmbed: {
      showPreviews: true,
    },
    wordCount: {
      onUpdate: (stats: { words: number; characters: number }) => {
        setWordCount(stats);
      },
    },
    initialData: editorContent || '<p></p>',
    placeholder: 'Start typing or insert extracted content...',
  };

  return (
    <div className="flex flex-col h-full bg-white dark:bg-gray-800">
      {/* Header with Save Button */}
      <div className="flex items-center justify-between p-2 border-b border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900">
        <div className="flex items-center gap-2">
          <FileText className="w-5 h-5 text-gray-500" />
          <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
            Document Editor
          </span>
          {currentDocument && (
            <span className="text-xs text-gray-500 dark:text-gray-400">
              - {currentDocument.name}
            </span>
          )}
        </div>
        <div className="flex items-center gap-4">
          <span className="text-xs text-gray-500 dark:text-gray-400">
            {wordCount.words} words, {wordCount.characters} characters
          </span>
          <button
            onClick={() => setShowWordExport(true)}
            disabled={!editorContent.trim()}
            className="flex items-center gap-2 px-3 py-1.5 bg-blue-500 hover:bg-blue-600 disabled:bg-blue-400 text-white rounded-lg text-sm font-medium transition-colors"
            title="Export to Word document"
          >
            <FileDown className="w-4 h-4" />
            Export Word
          </button>
          {currentDocument && (
            <button
              onClick={handleSave}
              disabled={isSaving}
              className="flex items-center gap-2 px-3 py-1.5 bg-primary-500 hover:bg-primary-600 disabled:bg-primary-400 text-white rounded-lg text-sm font-medium transition-colors"
            >
              {isSaving ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Save className="w-4 h-4" />
              )}
              Save
            </button>
          )}
        </div>
      </div>

      {/* Word Export Dialog */}
      <WordExportDialog
        isOpen={showWordExport}
        onClose={() => setShowWordExport(false)}
        content={editorContent}
        contentType="html"
      />

      {/* CKEditor */}
      <div className={`flex-1 overflow-hidden ckeditor-container ${darkMode ? 'ckeditor-dark' : ''}`}>
        <CKEditor
          editor={ClassicEditor}
          config={editorConfig}
          onReady={(editor) => {
            editorRef.current = editor;
            console.log('CKEditor is ready', editor);
            
            // Set up word count
            const wordCountPlugin = editor.plugins.get('WordCount');
            setWordCount({
              words: wordCountPlugin.words,
              characters: wordCountPlugin.characters,
            });
          }}
          onChange={(_event, editor) => {
            const data = editor.getData();
            setEditorContent(data);
            
            // Update word count
            const wordCountPlugin = editor.plugins.get('WordCount');
            setWordCount({
              words: wordCountPlugin.words,
              characters: wordCountPlugin.characters,
            });
          }}
          onError={(error, details) => {
            console.error('CKEditor error:', error, details);
          }}
        />
      </div>
    </div>
  );
};

export default CKEditorPanel;
