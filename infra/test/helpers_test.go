package terratest

import (
	"context"
	"encoding/json"
	"os"
	"testing"
	"time"

	"github.com/stretchr/testify/require"
	ycsdk "github.com/yandex-cloud/go-sdk"
	"github.com/yandex-cloud/go-sdk/iamkey"
)

type terraformOutput struct {
	Value string `json:"value"`
}

func loadOutputs(t *testing.T) map[string]terraformOutput {
	t.Helper()

	data, err := os.ReadFile("../outputs.json")
	require.NoError(t, err)

	var outputs map[string]terraformOutput

	require.NoError(t, json.Unmarshal(data, &outputs))

	return outputs
}

func outputValue(t *testing.T, outputs map[string]terraformOutput, name string) string {
	t.Helper()

	output, exists := outputs[name]

	require.True(t, exists, "Missing output: %s", name)
	require.NotEmpty(t, output.Value, "Empty output: %s", name)

	return output.Value
}

func cloudClient(t *testing.T) (context.Context, *ycsdk.SDK) {
	t.Helper()

	key, err := iamkey.ReadFromJSONFile("../authorized_key.json")
	require.NoError(t, err)

	credentials, err := ycsdk.ServiceAccountKey(key)
	require.NoError(t, err)

	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
	t.Cleanup(cancel)

	sdk, err := ycsdk.Build(ctx, ycsdk.Config{
		Credentials: credentials,
	})
	require.NoError(t, err)

	t.Cleanup(func() {
		closeCtx, closeCancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer closeCancel()

		require.NoError(t, sdk.Shutdown(closeCtx))
	})

	return ctx, sdk
}
