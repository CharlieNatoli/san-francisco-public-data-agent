import React from 'react';
import HumanMessage from '../components/messages/HumanMessage';
import AIMessage from '../components/messages/AIMessage';
import AIThinkingMessage from '../components/messages/AIThinkingMessage';
import ToolCall from '../components/messages/ToolCall';
import ToolResult from '../components/messages/ToolResult';

const MESSAGE_RENDERERS = {
  human: (message, index) => (
    <HumanMessage key={index} content={message.content} />
  ),
  
  ai: (message, index) => (
    <AIThinkingMessage key={index} content={message.content} />
  ),
  
  ai_summary: (message, index) => (
    <AIMessage key={index} content={message.content} />
  ),
  
  tool_call: (message, index) => (
    <ToolCall 
      key={index} 
      content={`Calling: ${message.metadata?.tool_name || 'Tool'}\nArguments: ${JSON.stringify(message.metadata?.tool_args || {}, null, 2)}`}
      toolName={message.metadata?.tool_name || 'Tool Call'}
    />
  ),
  
  tool_result: (message, index) => (
    <ToolResult 
      key={index} 
      content={message.content} 
      toolName={message.metadata?.tool_name || message.toolName || 'Tool Result'}
    />
  ),
  
  tool: (message, index) => (
    <ToolResult 
      key={index} 
      content={message.content} 
      toolName={message.metadata?.tool_name || message.toolName || 'Tool Result'}
    />
  )
};

export const renderMessage = (message, index) => {
  const renderer = MESSAGE_RENDERERS[message.type];
  return renderer ? renderer(message, index) : null;
};