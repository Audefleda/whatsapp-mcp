package main

import (
	"encoding/json"
	"reflect"
	"testing"
)

func TestTextMessageWithMentionMetadata(t *testing.T) {
	var req SendMessageRequest
	err := json.Unmarshal([]byte(`{"recipient":"test-group@g.us","message":"Hello @15550000001 and @100000000000001","mentions":["15550000001","100000000000001@lid"]}`), &req)
	if err != nil {
		t.Fatal(err)
	}
	msg := buildTextMessage(req.Message, req.Mentions)
	text := msg.GetExtendedTextMessage()
	want := []string{"15550000001@s.whatsapp.net", "100000000000001@lid"}
	if text.GetText() != req.Message || !reflect.DeepEqual(text.GetContextInfo().GetMentionedJID(), want) {
		t.Fatalf("text or mention metadata lost: %v", msg)
	}
	if msg.Conversation != nil {
		t.Fatal("mentioned text must use ExtendedTextMessage")
	}
}

func TestTextWithoutMentionsStaysPlain(t *testing.T) {
	for _, mentions := range [][]string{nil, {}, {"", "  ", "@"}} {
		msg := buildTextMessage("literal @15550000001", mentions)
		if msg.GetConversation() != "literal @15550000001" || msg.ExtendedTextMessage != nil {
			t.Fatalf("unexpected automatic mention: %v", msg)
		}
	}
}

func TestMentionNormalizationPreservesIdentityNamespace(t *testing.T) {
	want := []string{"15550000001@s.whatsapp.net", "100000000000001@lid", "15550000002@s.whatsapp.net"}
	got := normalizeMentionJIDs([]string{" @15550000001 ", "100000000000001@lid", "15550000002@s.whatsapp.net", ""})
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("got %v, want %v", got, want)
	}
}
