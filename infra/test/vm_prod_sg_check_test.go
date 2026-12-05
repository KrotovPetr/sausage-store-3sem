package terratest

import (
	"slices"
	"testing"

	"github.com/stretchr/testify/require"
	"github.com/yandex-cloud/go-genproto/yandex/cloud/compute/v1"
	"github.com/yandex-cloud/go-genproto/yandex/cloud/vpc/v1"
)

func TestProdSecurityGroup(t *testing.T) {
	outputs := loadOutputs(t)
	instanceID := outputValue(t, outputs, "vm_prod_id")
	groupID := outputValue(t, outputs, "security_group_id")
	expectedName := outputValue(t, outputs, "security_group_name")

	require.Equal(t, "sausage-store-sg", expectedName)

	ctx, sdk := cloudClient(t)

	instance, err := sdk.Compute().Instance().Get(ctx, &compute.GetInstanceRequest{
		InstanceId: instanceID,
	})
	require.NoError(t, err)

	attached := false

	for _, networkInterface := range instance.GetNetworkInterfaces() {
		if slices.Contains(networkInterface.GetSecurityGroupIds(), groupID) {
			attached = true
			break
		}
	}

	require.True(t, attached, "Expected security group is not attached to prod")

	group, err := sdk.VPC().SecurityGroup().Get(ctx, &vpc.GetSecurityGroupRequest{
		SecurityGroupId: groupID,
	})
	require.NoError(t, err)

	require.Equal(t, expectedName, group.GetName())
	require.Equal(t, instance.GetFolderId(), group.GetFolderId())
}
