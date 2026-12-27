from app.security import generate_keypair, sign, verify

def test_ed25519_round_trip():
    private, public = generate_keypair()
    message = b"agentmesh-test"
    signature = sign(private, message)
    assert verify(public, message, signature)

def test_wrong_key_is_rejected():
    private, public = generate_keypair()
    _, other_public = generate_keypair()
    signature = sign(private, b"challenge")
    assert not verify(other_public, b"challenge", signature)
