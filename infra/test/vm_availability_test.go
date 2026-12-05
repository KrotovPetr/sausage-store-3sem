package terratest

import (
	"net"
	"os"
	"testing"
	"time"

	"github.com/gruntwork-io/terratest/modules/retry"
	"github.com/stretchr/testify/require"
	"github.com/yandex-cloud/go-genproto/yandex/cloud/compute/v1"
)

func TestVirtualMachineAvailability(t *testing.T) {
	outputs := loadOutputs(t)
	folderID := os.Getenv("TF_VAR_folder_id")

	require.NotEmpty(t, folderID)

	cases := []struct {
		prefix string
		name   string
	}{
		{prefix: "vm_dev", name: "vm-dev"},
		{prefix: "vm_prod", name: "vm-prod"},
	}

	for _, testCase := range cases {
		t.Run(testCase.name, func(t *testing.T) {
			id := outputValue(t, outputs, testCase.prefix+"_id")
			name := outputValue(t, outputs, testCase.prefix+"_name")
			address := outputValue(t, outputs, testCase.prefix+"_address")

			require.Equal(t, testCase.name, name)
			require.NotNil(t, net.ParseIP(address))

			ctx, sdk := cloudClient(t)

			instance, err := sdk.Compute().Instance().Get(ctx, &compute.GetInstanceRequest{
				InstanceId: id,
			})
			require.NoError(t, err)

			require.Equal(t, testCase.name, instance.GetName())
			require.Equal(t, folderID, instance.GetFolderId())
			require.Equal(t, compute.Instance_RUNNING, instance.GetStatus())

			var actualAddress string

			for _, networkInterface := range instance.GetNetworkInterfaces() {
				actualAddress = networkInterface.GetPrimaryV4Address().GetOneToOneNat().GetAddress()

				if actualAddress == address {
					break
				}
			}

			require.Equal(t, address, actualAddress)

			_, err = retry.DoWithRetryContextE(
				t,
				ctx,
				"Wait for SSH on "+testCase.name,
				12,
				5*time.Second,
				func() (string, error) {
					connection, err := net.DialTimeout(
						"tcp",
						net.JoinHostPort(address, "22"),
						3*time.Second,
					)
					if err != nil {
						return "", err
					}

					defer connection.Close()

					return "SSH port is reachable", nil
				},
			)
			require.NoError(t, err)
		})
	}
}
