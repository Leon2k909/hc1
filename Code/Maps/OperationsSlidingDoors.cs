namespace Facepunch;

public sealed class OperationsSlidingDoors : Component
{
	[Property] public GameObject LeftOuter { get; set; }
	[Property] public GameObject LeftInner { get; set; }
	[Property] public GameObject RightOuter { get; set; }
	[Property] public GameObject RightInner { get; set; }

	[Sync( SyncFlags.FromHost )] public float OpenFraction { get; set; }

	protected override void OnFixedUpdate()
	{
		if ( Networking.IsHost )
		{
			var occupied = Scene.GetAllComponents<PlayerPawn>().Any( player =>
			{
				var offset = player.WorldPosition - WorldPosition;
				return MathF.Abs( offset.x ) < 150 && MathF.Abs( offset.y ) < 92
					&& offset.z > -24 && offset.z < 96;
			} );
			var step = Time.Delta / 0.55f;
			OpenFraction = occupied ? Math.Min( 1f, OpenFraction + step ) : Math.Max( 0f, OpenFraction - step );
		}

		var travel = OpenFraction * OpenFraction * (3f - 2f * OpenFraction);
		Move( LeftOuter, -45f - 15f * travel );
		Move( LeftInner, -15f - 45f * travel );
		Move( RightOuter, 45f + 15f * travel );
		Move( RightInner, 15f + 45f * travel );
	}

	private static void Move( GameObject panel, float position )
	{
		if ( panel.IsValid() )
			panel.LocalPosition = panel.LocalPosition.WithY( position );
	}
}
