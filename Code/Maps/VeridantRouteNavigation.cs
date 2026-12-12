namespace Facepunch;

/// <summary>Refresh the edited central routes after the saved navigation cache loads.</summary>
public sealed class VeridantRouteNavigation : Component
{
	public bool RefreshRequested { get; private set; }

	protected override void OnStart()
	{
		foreach ( var door in Scene.GetAllComponents<Door>() )
			door.GameObject.Tags.Add( "door" );
		Scene.NavMesh.ExcludedBodies.Add( "door" );
	}

	protected override void OnFixedUpdate()
	{
		if ( RefreshRequested || !Scene.NavMesh.IsEnabled || Scene.NavMesh.IsGenerating )
			return;

		RefreshRequested = true;
		// Include the pool bypass and balcony as well as the opened doorways. The
		// runtime scene can otherwise load tiles baked against the closed leaves.
		Scene.NavMesh.RequestTilesGeneration( BBox.FromPositionAndSize(
			new Vector3( -220, 0, 128 ), new Vector3( 1600, 1900, 512 ) ) );
	}
}
