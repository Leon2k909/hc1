namespace Facepunch;

public partial class ViewModel
{
	// Only the 24 retargeted rigs. The base clips and their animation events still play.
	private static float MotionScale( string model ) => model switch
	{
		"weapons/mp7/v_mp7.vmdl" or "weapons/p90/v_p90.vmdl" or "weapons/uzi/v_uzi.vmdl"
			or "weapons/m18/v_m18.vmdl" or "weapons/bizon/v_bizon.vmdl" or "weapons/vityaz/v_vityaz.vmdl"
			or "weapons/kastov74u/v_kastov74u.vmdl" => 1f,
		"weapons/rpk/v_rpk.vmdl" or "weapons/rpk16/v_rpk16.vmdl" or "weapons/l85a2/v_l85a2.vmdl"
			or "weapons/vepr12/v_vepr12.vmdl" or "weapons/fal/v_fal.vmdl" => .68f,
		"weapons/ak105/v_ak105.vmdl" or "weapons/ak12/v_ak12.vmdl" or "weapons/ak15/v_ak15.vmdl"
			or "weapons/ak74m/v_ak74m.vmdl" or "weapons/aug/v_aug.vmdl" or "weapons/famas/v_famas.vmdl"
			or "weapons/hk416/v_hk416.vmdl" or "weapons/kastov/v_kastov.vmdl" or "weapons/m16/v_m16.vmdl"
			or "weapons/m16a2/v_m16a2.vmdl" or "weapons/mcx/v_mcx.vmdl" or "weapons/spear/v_spear.vmdl" => .84f,
		_ => 0f
	};

	private float _reloadLean, _settle;
	private float _shoulderShift, _stepLift, _inspectFade;

	private void ApplyCarryMotion()
	{
		if ( IsThrowable || !ModelRenderer.IsValid() || !Equipment.IsValid() ) return;
		var scale = MotionScale( ModelRenderer.Model?.Name );
		if ( scale == 0f ) return;

		// Two different response times let the weight settle behind the hands.
		var dt = Time.Delta;
		var lean = Equipment.HasTag( "reloading" ) ? 1f : 0f;
		_reloadLean += (lean - _reloadLean) * (1f - MathF.Exp( -10f * dt ));
		_settle += (_reloadLean - _settle) * (1f - MathF.Exp( -5f * dt ));
		var lag = _reloadLean - _settle;

		// Follow the existing footstep clock. Smooth across a change of pace or a missed step.
		var stride = LastStepProgress * (2f * MathF.PI);
		var moving = Owner.IsGrounded && !Owner.IsSliding ? lenMult.Clamp( 0f, 1f ) : 0f;
		var follow = 1f - MathF.Exp( -16f * dt );
		_shoulderShift += (MathF.Sin( stride - .45f ) * moving - _shoulderShift) * follow;
		_stepLift += (MathF.Cos( stride * 2f - .8f ) * moving - _stepLift) * follow;

		// This is a local presentation layer. The camera and the centred pose stay fixed.
		var fade = 1f - AimProgress * AimProgress * (3f - 2f * AimProgress);
		var weight = scale * fade * (GameSettingsSystem.Current.ViewBob / 100f).Clamp( 0f, 1f );
		weight *= 1f - MathF.Max( Owner.MantleBlend, MathF.Max( Owner.PipeClimbBlend, Owner.SlideBlend ) );
		_inspectFade += ((IsInspecting ? 1f : 0f) - _inspectFade) * follow;
		weight *= 1f - _inspectFade;
		if ( weight <= 0f ) return;

		var phase = Time.Now * (1.32f + .28f * scale);
		var breath = (MathF.Sin( phase ) + .17f * MathF.Sin( 2f * phase - .55f )) * (1f - moving);
		var lift = .105f * breath - .115f * _stepLift;
		var drift = .06f * MathF.Sin( phase - .8f ) + .19f * _shoulderShift;
		var offset = new Vector3( -.08f * _stepLift - .18f * lag, .12f + drift, -.25f + lift - .21f * _reloadLean );
		var turn = new Angles( .42f - .31f * breath + .32f * _stepLift, .34f * _shoulderShift,
			-1.55f + .23f * breath - 1.08f * _shoulderShift + 1.8f * _reloadLean + 2.4f * lag );
		WorldPosition += WorldRotation * (offset * weight);
		WorldRotation *= (turn * weight).ToRotation();
	}
}
