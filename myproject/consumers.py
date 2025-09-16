import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from datetime import datetime
from .models import Message, Conversation

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.conversation_id = self.scope['url_route']['kwargs']['conversation_id']
        self.room_group_name = f'chat_{self.conversation_id}'

        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        # Accept the connection
        await self.accept()

        # Send message to user that connection was successful
        await self.send(text_data=json.dumps({
            'type': 'connection_established',
            'message': 'Connected to chat!'
        }))

    async def disconnect(self, close_code):
        # Leave room group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    # Receive message from WebSocket
    async def receive(self, text_data):
        data = json.loads(text_data)
        message_type = data.get('type', 'message')

        if message_type == 'message':
            message = data['message']
            sender_id = data['sender_id']
            sender_type = data['sender_type']

            # Save message to database
            message_id = await self.save_message(
                conversation_id=self.conversation_id,
                content=message,
                sender_id=sender_id,
                sender_type=sender_type
            )

            # Format timestamp
            timestamp = datetime.now().strftime("%b %d, %I:%M %p")

            # Send message to room group
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'chat_message',
                    'message': message,
                    'sender_id': sender_id,
                    'sender_type': sender_type,
                    'message_id': message_id,
                    'timestamp': timestamp
                }
            )

    # Receive message from room group
    async def chat_message(self, event):
        # Send message to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            'message': event['message'],
            'sender_id': event['sender_id'],
            'sender_type': event['sender_type'],
            'message_id': event['message_id'],
            'timestamp': event['timestamp']
        }))

    @database_sync_to_async
    def save_message(self, conversation_id, content, sender_id, sender_type):
        # Save message to database
        message_data = {
            'conversation_id': conversation_id,
            'content': content,
            'sender_id': sender_id,
            'sender_type': sender_type,
            'timestamp': datetime.now()
        }
        return Message.create(message_data) 