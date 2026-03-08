import axios from 'axios';
import { ExtractionResult, Document, Page } from './store';

const API_BASE = '/api';

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

// OCR API
export const ocrApi = {
  extract: async (
    imageData: string,
    model: string,
    extractionType: 'text' | 'formula'
  ): Promise<ExtractionResult> => {
    const response = await api.post('/ocr/extract', {
      image_data: imageData,
      model,
      extraction_type: extractionType,
    });
    return response.data;
  },

  getModels: async () => {
    const response = await api.get('/ocr/models');
    return response.data;
  },
};

// Document API
export const documentApi = {
  create: async (name: string = 'Untitled Document'): Promise<Document> => {
    const response = await api.post('/documents/', { name });
    return response.data;
  },

  getAll: async (): Promise<Document[]> => {
    const response = await api.get('/documents/');
    return response.data;
  },

  get: async (id: number): Promise<Document> => {
    const response = await api.get(`/documents/${id}`);
    return response.data;
  },

  update: async (id: number, name: string): Promise<Document> => {
    const response = await api.put(`/documents/${id}?name=${encodeURIComponent(name)}`);
    return response.data;
  },

  delete: async (id: number): Promise<void> => {
    await api.delete(`/documents/${id}`);
  },
};

// Page API
export const pageApi = {
  create: async (
    documentId: number,
    content: string = '',
    contentJson?: Record<string, unknown>,
    plainText: string = ''
  ): Promise<Page> => {
    const response = await api.post(`/documents/${documentId}/pages`, {
      document_id: documentId,
      content,
      content_json: contentJson,
      plain_text: plainText,
    });
    return response.data;
  },

  getAll: async (documentId: number): Promise<Page[]> => {
    const response = await api.get(`/documents/${documentId}/pages`);
    return response.data;
  },

  get: async (documentId: number, pageId: number): Promise<Page> => {
    const response = await api.get(`/documents/${documentId}/pages/${pageId}`);
    return response.data;
  },

  update: async (
    documentId: number,
    pageId: number,
    content?: string,
    contentJson?: Record<string, unknown>,
    plainText?: string,
    pageOrder?: number
  ): Promise<Page> => {
    const response = await api.put(`/documents/${documentId}/pages/${pageId}`, {
      content,
      content_json: contentJson,
      plain_text: plainText,
      page_order: pageOrder,
    });
    return response.data;
  },

  delete: async (documentId: number, pageId: number): Promise<void> => {
    await api.delete(`/documents/${documentId}/pages/${pageId}`);
  },

  reorder: async (documentId: number, pageIds: number[]): Promise<Page[]> => {
    const response = await api.post(`/documents/${documentId}/pages/reorder`, {
      page_ids: pageIds,
    });
    return response.data;
  },
};

// Export API
export const exportApi = {
  exportDocument: async (
    documentId: number,
    format: 'pdf' | 'text' = 'pdf',
    deleteAfter: boolean = false
  ): Promise<{ success: boolean; file_path?: string; error?: string }> => {
    const response = await api.post('/export/', {
      document_id: documentId,
      format,
      delete_after: deleteAfter,
    });
    return response.data;
  },

  downloadUrl: (filename: string): string => {
    return `${API_BASE}/export/download/${filename}`;
  },

  deleteFile: async (filename: string): Promise<void> => {
    await api.delete(`/export/file/${filename}`);
  },
};

// Word Document API
export interface ContentBlock {
  type: 'heading' | 'paragraph' | 'formula';
  content: string;
  level?: number;
}

export interface WordExportResponse {
  success: boolean;
  message: string;
  file_path?: string;
}

export const wordApi = {
  // Get default documents folder path
  getDefaultPath: async (): Promise<{ path: string; exists: boolean }> => {
    const response = await api.get('/word/default-path');
    return response.data;
  },

  // Validate if a path exists and is writable
  validatePath: async (path: string): Promise<{
    path: string;
    exists: boolean;
    is_directory: boolean;
    writable: boolean;
    error?: string;
  }> => {
    const response = await api.post(`/word/validate-path?path=${encodeURIComponent(path)}`);
    return response.data;
  },

  // Create a Word document with content blocks
  createDocument: async (
    filePath: string,
    fileName: string,
    contentBlocks: ContentBlock[],
    title?: string
  ): Promise<WordExportResponse> => {
    const response = await api.post('/word/create', {
      file_path: filePath,
      file_name: fileName,
      content_blocks: contentBlocks,
      title: title,
    });
    return response.data;
  },

  // Quick export - simplified content export
  quickExport: async (
    filePath: string,
    fileName: string,
    content: string,
    contentType: 'text' | 'formula' = 'text'
  ): Promise<WordExportResponse> => {
    const response = await api.post('/word/quick-export', {
      file_path: filePath,
      file_name: fileName,
      content: content,
      content_type: contentType,
    });
    return response.data;
  },
};

export default api;
