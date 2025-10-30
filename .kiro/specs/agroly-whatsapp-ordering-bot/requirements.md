# Requirements Document

## Introduction

The Agroly WhatsApp Ordering Bot is an AI-powered conversational system that enables customers to order fresh vegetables through WhatsApp. The system integrates with WhatsApp Business API, uses LangGraph for conversation orchestration, ChatGPT for natural language understanding, and PostgreSQL for data persistence. The bot handles user authentication via webhook verification, product catalog browsing, order placement, and order management.

## Glossary

- **Ordering Bot**: The AI-powered conversational agent that interacts with customers via WhatsApp
- **WhatsApp Business API**: The messaging platform interface used to send and receive messages
- **LangGraph Agent**: The state machine framework that orchestrates conversation flow and tool execution
- **ChatGPT**: The OpenAI language model used for natural language understanding and generation
- **PostgreSQL Database**: The relational database system that stores users, products, orders, and conversation state
- **Webhook Handler**: The FastAPI endpoint that receives and processes incoming WhatsApp messages
- **User Authentication System**: The mechanism that verifies and manages user identity based on WhatsApp phone numbers
- **Product Catalog**: The collection of available vegetables with pricing and availability information
- **Order Entity**: A customer's vegetable order including items, quantities, delivery details, and payment status
- **Conversation State**: The current context and progress of a user's interaction with the bot
- **Chatwoot**: The customer engagement platform that stores conversation history and enables human agent handoff

## Requirements

### Requirement 1

**User Story:** As a customer, I want to authenticate automatically when I message the bot, so that I can start ordering without manual login steps

#### Acceptance Criteria

1. WHEN the Webhook Handler receives a message from a new WhatsApp number, THE User Authentication System SHALL create a user record with the phone number as the unique identifier
2. WHEN the Webhook Handler receives a message from an existing WhatsApp number, THE User Authentication System SHALL retrieve the existing user record
3. THE User Authentication System SHALL associate all subsequent messages and orders with the authenticated user's phone number
4. THE User Authentication System SHALL store user profile information including name, delivery address, and order history in the PostgreSQL Database

### Requirement 2

**User Story:** As a customer, I want to browse available vegetables and their prices, so that I can decide what to order

#### Acceptance Criteria

1. WHEN a customer requests the product list, THE LangGraph Agent SHALL retrieve current vegetable offerings from the Product Catalog
2. THE Ordering Bot SHALL display vegetables with their names, prices per kilogram, and availability status
3. WHEN product information is requested, THE LangGraph Agent SHALL query the PostgreSQL Database for real-time inventory data
4. THE Product Catalog SHALL include at minimum potatoes, onions, tomatoes, and cucumbers with their respective prices

### Requirement 3

**User Story:** As a customer, I want to add vegetables to my order through natural conversation, so that I can order easily without complex commands

#### Acceptance Criteria

1. WHEN a customer mentions a vegetable and quantity in natural language, THE ChatGPT SHALL extract the product name and quantity
2. THE LangGraph Agent SHALL validate the extracted product exists in the Product Catalog
3. WHEN a valid product and quantity are identified, THE Ordering Bot SHALL add the item to the customer's current Order Entity
4. THE Ordering Bot SHALL confirm each added item with the customer including product name, quantity, and subtotal price
5. THE LangGraph Agent SHALL maintain the Conversation State to track items being added across multiple messages

### Requirement 4

**User Story:** As a customer, I want to review my order before confirming, so that I can verify everything is correct

#### Acceptance Criteria

1. WHEN a customer requests order review, THE Ordering Bot SHALL display all items in the current Order Entity with quantities and prices
2. THE Ordering Bot SHALL calculate and display the total order amount
3. THE Ordering Bot SHALL display the delivery day as Saturday
4. WHEN displaying the order summary, THE Ordering Bot SHALL inform the customer about the pay-on-delivery payment method

### Requirement 5

**User Story:** As a customer, I want to modify my order before confirming, so that I can correct mistakes or change quantities

#### Acceptance Criteria

1. WHEN a customer requests to remove an item, THE LangGraph Agent SHALL delete the specified item from the Order Entity
2. WHEN a customer requests to change a quantity, THE LangGraph Agent SHALL update the quantity for the specified item in the Order Entity
3. WHEN an order modification occurs, THE Ordering Bot SHALL display the updated order summary with the new total
4. THE LangGraph Agent SHALL persist order modifications to the PostgreSQL Database

### Requirement 6

**User Story:** As a customer, I want to confirm my order and provide delivery details, so that I can complete my purchase

#### Acceptance Criteria

1. WHEN a customer confirms their order, THE LangGraph Agent SHALL prompt for delivery address if not already stored
2. WHEN a customer provides a delivery address, THE User Authentication System SHALL store the address in the user's profile
3. WHEN all required information is collected, THE LangGraph Agent SHALL create a confirmed Order Entity in the PostgreSQL Database with status "confirmed"
4. THE Ordering Bot SHALL send an order confirmation message with order number, items, total amount, and delivery date
5. THE LangGraph Agent SHALL mark the order as "pay_on_delivery" for payment method

### Requirement 7

**User Story:** As a customer, I want to view my past orders, so that I can track my order history and reorder favorites

#### Acceptance Criteria

1. WHEN a customer requests order history, THE LangGraph Agent SHALL query the PostgreSQL Database for all orders associated with the user's phone number
2. THE Ordering Bot SHALL display past orders with order number, date, items, and total amount
3. THE Ordering Bot SHALL display the current status of each order including "confirmed", "delivered", or "cancelled"
4. WHEN a customer selects a past order, THE LangGraph Agent SHALL provide an option to reorder the same items

### Requirement 8

**User Story:** As a system administrator, I want the bot to handle errors gracefully, so that customers have a smooth experience even when issues occur

#### Acceptance Criteria

1. WHEN the PostgreSQL Database connection fails, THE Ordering Bot SHALL inform the customer of a temporary issue and suggest trying again later
2. WHEN the ChatGPT API fails to respond, THE LangGraph Agent SHALL retry the request up to three times with exponential backoff
3. WHEN an unrecognized product name is mentioned, THE Ordering Bot SHALL ask for clarification and suggest similar available products
4. WHEN the WhatsApp Business API webhook receives malformed data, THE Webhook Handler SHALL log the error and return a 200 status code to prevent retries
5. THE Ordering Bot SHALL maintain Conversation State persistence so that conversations can resume after system errors

### Requirement 9

**User Story:** As a developer, I want the system to be containerized and easy to deploy, so that I can run it consistently across environments

#### Acceptance Criteria

1. THE system SHALL include a Docker Compose configuration that orchestrates the FastAPI application and PostgreSQL Database
2. THE Docker Compose configuration SHALL define environment variables for OpenAI API keys, WhatsApp API credentials, and database connection strings
3. WHEN the Docker Compose stack starts, THE PostgreSQL Database SHALL automatically initialize with required schema for users, products, orders, and conversation state
4. THE FastAPI application container SHALL expose the webhook endpoint on a configurable port
5. THE system SHALL include a README with instructions for setting up WhatsApp Business API webhooks and environment variables

### Requirement 10

**User Story:** As a system, I want to use LangGraph's agent framework properly, so that conversation flow is maintainable and extensible

#### Acceptance Criteria

1. THE LangGraph Agent SHALL define a state graph with nodes for greeting, product_browsing, order_building, order_review, order_confirmation, and order_history
2. THE LangGraph Agent SHALL implement tools for database operations including add_to_order, remove_from_order, get_products, create_order, and get_order_history
3. THE LangGraph Agent SHALL use ChatGPT as the language model for all natural language understanding and generation
4. THE LangGraph Agent SHALL persist Conversation State to the PostgreSQL Database to enable conversation resumption
5. THE LangGraph Agent SHALL define conditional edges that route conversation flow based on user intent and current state

### Requirement 11

**User Story:** As a customer support manager, I want all conversations saved to Chatwoot, so that I can review customer interactions and provide human support when needed

#### Acceptance Criteria

1. WHEN the Webhook Handler receives a WhatsApp message, THE system SHALL forward the message to Chatwoot via its API
2. WHEN the Ordering Bot sends a response, THE system SHALL log the bot's message to Chatwoot under the same conversation thread
3. THE system SHALL create or update a Chatwoot contact record with the customer's WhatsApp phone number and profile information
4. THE system SHALL tag conversations in Chatwoot with labels including "bot", "order_placed", "order_confirmed" based on conversation outcomes
5. WHEN a customer requests human assistance, THE LangGraph Agent SHALL notify Chatwoot and pause automated responses until a human agent responds
