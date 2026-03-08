import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export interface ExtractionResult {
  success: boolean;
  text?: string;
  latex?: string;
  mathml?: string;
  model_used: string;
  extraction_type: 'text' | 'formula';
  error?: string;
}

export interface Page {
  id: number;
  document_id: number;
  page_order: number;
  content: string;
  content_json?: Record<string, unknown>;
  plain_text: string;
  created_at: string;
  updated_at?: string;
}

export interface Document {
  id: number;
  name: string;
  created_at: string;
  updated_at?: string;
  is_exported: boolean;
}

interface AppState {
  // Theme
  darkMode: boolean;
  toggleDarkMode: () => void;

  // Image
  uploadedImage: string | null;
  setUploadedImage: (image: string | null) => void;

  // Selection tool
  selectionMode: 'text' | 'formula';
  setSelectionMode: (mode: 'text' | 'formula') => void;

  // OCR Model
  textModel: 'paddleocr' | 'easyocr' | 'pix2text';
  setTextModel: (model: 'paddleocr' | 'easyocr' | 'pix2text') => void;

  // Formula Model
  formulaModel: 'pix2tex' | 'pix2text';
  setFormulaModel: (model: 'pix2tex' | 'pix2text') => void;

  // Extraction result
  extractionResult: ExtractionResult | null;
  setExtractionResult: (result: ExtractionResult | null) => void;
  isExtracting: boolean;
  setIsExtracting: (loading: boolean) => void;

  // Output format toggle
  outputFormat: 'text' | 'latex' | 'mathml' | 'preview';
  setOutputFormat: (format: 'text' | 'latex' | 'mathml' | 'preview') => void;

  // Document management
  currentDocument: Document | null;
  setCurrentDocument: (doc: Document | null) => void;
  pages: Page[];
  setPages: (pages: Page[]) => void;
  currentPageId: number | null;
  setCurrentPageId: (id: number | null) => void;

  // Editor content
  editorContent: string;
  setEditorContent: (content: string) => void;
  editorJson: Record<string, unknown> | null;
  setEditorJson: (json: Record<string, unknown> | null) => void;

  // Loading states
  isSaving: boolean;
  setIsSaving: (saving: boolean) => void;
  isExporting: boolean;
  setIsExporting: (exporting: boolean) => void;

  // Word export
  wordExportPath: string;
  setWordExportPath: (path: string) => void;
  wordExportFileName: string;
  setWordExportFileName: (name: string) => void;
  showWordExportDialog: boolean;
  setShowWordExportDialog: (show: boolean) => void;
}

export const useStore = create<AppState>()(
  persist(
    (set) => ({
      // Theme
      darkMode: false,
      toggleDarkMode: () => set((state) => ({ darkMode: !state.darkMode })),

      // Image
      uploadedImage: null,
      setUploadedImage: (image) => set({ uploadedImage: image }),

      // Selection tool
      selectionMode: 'text',
      setSelectionMode: (mode) => set({ selectionMode: mode }),

      // OCR Model - default to easyocr as it's more reliable
      textModel: 'easyocr',
      setTextModel: (model) => set({ textModel: model }),

      // Formula Model - default to pix2tex
      formulaModel: 'pix2tex',
      setFormulaModel: (model) => set({ formulaModel: model }),

      // Extraction result
      extractionResult: null,
      setExtractionResult: (result) => set({ extractionResult: result }),
      isExtracting: false,
      setIsExtracting: (loading) => set({ isExtracting: loading }),

      // Output format toggle
      outputFormat: 'text',
      setOutputFormat: (format) => set({ outputFormat: format }),

      // Document management
      currentDocument: null,
      setCurrentDocument: (doc) => set({ currentDocument: doc }),
      pages: [],
      setPages: (pages) => set({ pages }),
      currentPageId: null,
      setCurrentPageId: (id) => set({ currentPageId: id }),

      // Editor content
      editorContent: '',
      setEditorContent: (content) => set({ editorContent: content }),
      editorJson: null,
      setEditorJson: (json) => set({ editorJson: json }),

      // Loading states
      isSaving: false,
      setIsSaving: (saving) => set({ isSaving: saving }),
      isExporting: false,
      setIsExporting: (exporting) => set({ isExporting: exporting }),

      // Word export
      wordExportPath: '',
      setWordExportPath: (path) => set({ wordExportPath: path }),
      wordExportFileName: '',
      setWordExportFileName: (name) => set({ wordExportFileName: name }),
      showWordExportDialog: false,
      setShowWordExportDialog: (show) => set({ showWordExportDialog: show }),
    }),
    {
      name: 'ocr-agent-storage',
      partialize: (state) => ({
        darkMode: state.darkMode,
        textModel: state.textModel,
        formulaModel: state.formulaModel,
        wordExportPath: state.wordExportPath,
      }),
    }
  )
);
