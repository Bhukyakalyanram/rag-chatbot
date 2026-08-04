import { request } from './client';

export const api = {
  // Auth
  register: (body)          => request('/auth/register', { method: 'POST', body }),
  login:    (body)          => request('/auth/login',    { method: 'POST', body }),
  me:       ()              => request('/auth/me'),

  // Chat
  sendMessage: (body)       => request('/chat/message', { method: 'POST', body }),

  // Conversations
  listConversations: ()       => request('/conversations'),
  getMessages: (id)           => request(`/conversations/${id}/messages`),
  deleteConversation: (id)    => request(`/conversations/${id}`, { method: 'DELETE' }),

  // Documents
  listDocuments: ()           => request('/documents'),
  uploadDocument: (formData)  => request('/documents/upload', { method: 'POST', body: formData, isForm: true }),
  deleteDocument: (id)        => request(`/documents/${id}`, { method: 'DELETE' }),

  // Collections
  listCollections: ()         => request('/collections'),

  // Feedback
  submitFeedback: (body)      => request('/feedback', { method: 'POST', body }),
  listReviewQueue: (include)  => request(`/feedback/review-queue?include_reviewed=${include ? 'true' : 'false'}`),
  resolveReview: (msgId)      => request(`/feedback/review-queue/${msgId}/resolve`, { method: 'POST' }),

  // Users
  listUsers: ()               => request('/users'),
  updateUser: (id, body)      => request(`/users/${id}`, { method: 'PATCH', body }),

  // Admin / Analytics
  getSummary:   ()            => request('/admin/summary'),
  getAnalytics: ()            => request('/analytics/dashboard'),
};
