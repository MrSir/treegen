import pytest
import pytest_mock

from treegen.services.imaging.tangent_normal_encoder import CaptureBasis, TangentNormalEncoder


def test_tangent_normal_encoder_tangent(mocker: pytest_mock.MockerFixture) -> None:
    normalize = mocker.patch(
        "treegen.services.imaging.tangent_normal_encoder.vector_math.normalize",
        return_value=(0.0, 0.6, 0.8),
    )
    dot = mocker.patch("treegen.services.imaging.tangent_normal_encoder.vector_math.dot", side_effect=[0.1, 0.2, 0.3])
    basis = CaptureBasis((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

    actual = TangentNormalEncoder(basis).tangent([0.0, 3.0, 4.0])

    assert (0.1, -0.2, -0.3) == actual
    normalize.assert_called_once_with([0.0, 3.0, 4.0])
    assert [
        mocker.call((0.0, 0.6, 0.8), basis.right),
        mocker.call((0.0, 0.6, 0.8), basis.up),
        mocker.call((0.0, 0.6, 0.8), basis.forward),
    ] == dot.call_args_list


def test_tangent_normal_encoder_encode(mocker: pytest_mock.MockerFixture) -> None:
    tangent = mocker.patch(
        "treegen.services.imaging.tangent_normal_encoder.TangentNormalEncoder.tangent",
        return_value=(0.0, 1.0, -1.0),
    )
    basis = CaptureBasis((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

    actual = TangentNormalEncoder(basis).encode((0.2, 0.4, 0.6))

    assert pytest.approx((0.5, 1.0, 0.0)) == actual
    tangent.assert_called_once_with((0.2, 0.4, 0.6))
